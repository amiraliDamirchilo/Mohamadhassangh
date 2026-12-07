"""Direct browser → Vercel Blob uploads for the admin.

Files go from the admin's browser straight to Blob (multipart for big videos),
so Django never has to receive the upload. That avoids request-size limits on
hosts such as Vercel (4.5 MB) and keeps the server free during long uploads.

Flow:
  1. The admin picks a file in a BlobFileInput widget.
  2. JS asks `blob_upload_token` for a short-lived client token that only allows
     that pathname prefix, content type (image/* or video/*) and size.
  3. JS uploads with the official @vercel/blob client and puts the resulting
     pathname into a hidden `<field>__blob` input; the real file input is cleared.
  4. On save, BlobUploadFormMixin checks the pathname and stores it on the model.

Without a BLOB_READ_WRITE_TOKEN everything falls back to normal Django uploads.
"""

import json
import os
import urllib.request

from django import forms
from django.apps import apps
from django.conf import settings
from django.contrib import admin
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.admin.widgets import AdminFileWidget
from django.db import models
from django.http import JsonResponse
from django.templatetags.static import static
from django.urls import path, reverse
from django.utils.html import format_html
from django.utils.text import get_valid_filename
from django.views.decorators.http import require_POST

from . import blob

BLOB_SUFFIX = "__blob"


def blob_enabled():
    return bool(getattr(settings, "BLOB_READ_WRITE_TOKEN", ""))


def _kind(model_field):
    return "image" if isinstance(model_field, models.ImageField) else "video"


def _upload_dir(model_field):
    upload_to = model_field.upload_to
    if callable(upload_to):  # not used here, but keep it safe
        raise ValueError("Callable upload_to is not supported for direct uploads.")
    return upload_to.rstrip("/") + "/"


def _resolve_field(spec):
    """'portfolio.project.video' -> model field, only for portfolio FileFields."""
    try:
        app_label, model_name, field_name = spec.split(".")
        if app_label != "portfolio":
            return None
        field = apps.get_model(app_label, model_name)._meta.get_field(field_name)
    except (ValueError, LookupError, Exception):
        return None
    return field if isinstance(field, models.FileField) else None


# --------------------------------------------------------------------------
# Token endpoint
# --------------------------------------------------------------------------
@staff_member_required
@require_POST
def blob_upload_token(request):
    if not blob_enabled():
        return JsonResponse({"error": "Vercel Blob is not configured."}, status=400)
    try:
        data = json.loads(request.body or b"{}")
    except ValueError:
        return JsonResponse({"error": "Bad request."}, status=400)

    field = _resolve_field(str(data.get("field", "")))
    if field is None:
        return JsonResponse({"error": "Unknown field."}, status=400)

    filename = get_valid_filename(os.path.basename(str(data.get("filename", ""))))[:120] or "file"
    pathname = _upload_dir(field) + filename.lower()
    kind = _kind(field)
    token = blob.generate_client_token(
        pathname,
        allowed_content_types=["image/*"] if kind == "image" else ["video/*"],
        maximum_size_in_bytes=settings.BLOB_MAX_UPLOAD_MB * 1024 * 1024,
        valid_seconds=60 * 60,  # long enough for big multipart uploads
    )
    return JsonResponse({"clientToken": token, "pathname": pathname})


def get_urls():
    return [path("blob-upload-token/", blob_upload_token, name="portfolio_blob_upload_token")]


# --------------------------------------------------------------------------
# Widget + form + admin mixins
# --------------------------------------------------------------------------
class BlobFileInput(AdminFileWidget):
    def __init__(self, field_spec, kind, attrs=None):
        self.field_spec = field_spec
        self.kind = kind
        attrs = {"accept": "image/*" if kind == "image" else "video/*", **(attrs or {})}
        super().__init__(attrs)

    def render(self, name, value, attrs=None, renderer=None):
        file_input = super().render(name, value, attrs, renderer)
        preview = ""
        if value and getattr(value, "url", None):
            if self.kind == "image":
                preview = format_html('<img src="{}" alt="">', value.url)
            else:
                preview = format_html('<video src="{}#t=0.1" controls preload="metadata" playsinline></video>', value.url)
        if not blob_enabled():
            return format_html('{}<div class="blob-preview">{}</div>', file_input, preview)
        return format_html(
            '<div class="blob-upload" data-field="{}" data-kind="{}" data-token-url="{}">'
            '{}<input type="hidden" name="{}" value="">'
            '<div class="blob-status" hidden><div class="blob-bar"><span></span></div><p></p></div>'
            '<div class="blob-preview">{}</div>'
            "</div>",
            self.field_spec, self.kind, reverse("admin:portfolio_blob_upload_token"),
            file_input, name + BLOB_SUFFIX, preview,
        )


class BlobUploadFormMixin:
    """Accept `<field>__blob` pathnames produced by the browser upload."""

    def clean(self):
        cleaned = super().clean()
        if not blob_enabled():
            return cleaned
        for name, form_field in self.fields.items():
            if not isinstance(form_field.widget, BlobFileInput):
                continue
            pathname = (self.data.get(name + BLOB_SUFFIX) or "").strip()
            if not pathname:
                continue
            model_field = self._meta.model._meta.get_field(name)
            if (
                not pathname.startswith(_upload_dir(model_field))
                or ".." in pathname
                or len(pathname) > model_field.max_length
                or not _blob_exists(pathname)
            ):
                self.add_error(name, "The uploaded file could not be verified. Please upload it again.")
                continue
            self.errors.pop(name, None)
            cleaned[name] = pathname
        return cleaned


def _blob_exists(pathname):
    req = urllib.request.Request(blob.public_url(pathname), method="HEAD")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status == 200
    except Exception:
        return False


class BlobUploadAdminMixin(admin.ModelAdmin):
    def get_urls(self):
        # Must come before the default patterns (they end in a catch-all).
        return get_urls() + super().get_urls()

    def get_form(self, request, obj=None, **kwargs):
        base = kwargs.get("form", self.form)
        kwargs["form"] = type(f"Blob{base.__name__}", (BlobUploadFormMixin, base), {})
        return super().get_form(request, obj, **kwargs)

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if isinstance(db_field, models.FileField):
            spec = f"{db_field.model._meta.app_label}.{db_field.model._meta.model_name}.{db_field.name}"
            kwargs["widget"] = BlobFileInput(spec, _kind(db_field))
        return super().formfield_for_dbfield(db_field, request, **kwargs)

    @property
    def media(self):
        extra = forms.Media(
            css={"all": [static("portfolio/admin/blob-upload.css")]},
            js=[static("portfolio/admin/vercel-blob-client.js"), static("portfolio/admin/blob-upload.js")]
            if blob_enabled() else [],
        )
        return super().media + extra
