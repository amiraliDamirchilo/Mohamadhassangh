from django.contrib import admin
from django.db.models import Count
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.html import format_html

from .admin_blob import BlobUploadAdminMixin
from .models import (
    Category,
    ContactMessage,
    Project,
    Service,
    SiteContent,
    Skill,
    Stat,
    Testimonial,
)


# --------------------------------------------------------------------------
# Website text (singleton)
# --------------------------------------------------------------------------
class StatInline(admin.TabularInline):
    model = Stat
    extra = 0
    fields = ("value", "suffix", "label", "order")


class SkillInline(admin.TabularInline):
    model = Skill
    extra = 0
    fields = ("name", "order")


@admin.register(SiteContent)
class SiteContentAdmin(BlobUploadAdminMixin, admin.ModelAdmin):
    inlines = [StatInline, SkillInline]
    save_on_top = True
    fieldsets = (
        ("Branding & SEO", {
            "fields": (
                "page_title", "meta_description",
                ("logo_initials", "brand_name", "brand_surname"),
                "nav_cta_text",
            ),
        }),
        ("Hero", {
            "description": "The first screen visitors see. Hero stats are edited at the bottom of this page.",
            "fields": (
                "hero_badge", "hero_line_1", "hero_line_2", "hero_line_3", "hero_subtitle",
                ("hero_primary_button", "hero_secondary_button"), "reel_video", "reel_url",
                "marquee_items",
            ),
        }),
        ("Hero images", {
            "description": "Optional. Leave empty to keep the built-in pictures.",
            "classes": ("collapse",),
            "fields": ("hero_image_desktop", "hero_image_mobile"),
        }),
        ("About", {
            "description": "Skill tags are edited at the bottom of this page.",
            "fields": (
                "about_eyebrow", "about_title", "about_body", "about_card_initials",
                ("about_chip_1", "about_chip_2", "about_chip_3"),
            ),
        }),
        ("Services section", {
            "description": "The service cards themselves are under “Services”.",
            "fields": ("services_eyebrow", "services_title", "services_subtitle"),
        }),
        ("Work section", {
            "description": "Projects and categories have their own pages.",
            "fields": ("work_eyebrow", "work_title", "work_subtitle", "work_all_label"),
        }),
        ("Testimonials section", {
            "fields": ("testimonials_eyebrow", "testimonials_title"),
        }),
        ("Contact", {
            "fields": (
                "contact_eyebrow", "contact_title", "contact_subtitle",
                ("email", "whatsapp"), ("telegram", "instagram"),
                "form_button_text", "form_success_message",
            ),
        }),
        ("Footer", {
            "fields": (("footer_name", "footer_surname"), "footer_credit"),
        }),
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        # There is only one row: jump straight to its edit form.
        obj = SiteContent.load()
        return redirect(reverse("admin:portfolio_sitecontent_change", args=[obj.pk]))


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ("title", "icon", "is_active", "order")
    list_editable = ("is_active", "order")
    search_fields = ("title", "description")


@admin.register(Testimonial)
class TestimonialAdmin(admin.ModelAdmin):
    list_display = ("name", "role", "rating", "is_active", "order")
    list_editable = ("is_active", "order")
    search_fields = ("name", "role", "quote")


# --------------------------------------------------------------------------
# Portfolio
# --------------------------------------------------------------------------
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "project_count", "order")
    list_editable = ("order",)
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_project_count=Count("projects"))

    @admin.display(description="projects", ordering="_project_count")
    def project_count(self, obj):
        url = reverse("admin:portfolio_project_changelist") + f"?category__id__exact={obj.pk}"
        return format_html('<a href="{}">{}</a>', url, obj._project_count)


@admin.register(Project)
class ProjectAdmin(BlobUploadAdminMixin, admin.ModelAdmin):
    list_display = ("preview", "title", "category", "media_type", "layout", "is_published", "order")
    list_display_links = ("preview", "title")
    list_editable = ("category", "layout", "is_published", "order")
    list_filter = ("category", "layout", "is_published")
    search_fields = ("title", "description")
    list_per_page = 50
    autocomplete_fields = ("category",)
    fieldsets = (
        (None, {"fields": ("title", "category", "layout", "is_published", "order")}),
        ("Media", {
            "description": "Upload a video, or paste a YouTube link, or upload just an image. "
            "Layout switches to vertical automatically for portrait videos.",
            "fields": ("video", "youtube_url", "thumbnail", "external_url"),
        }),
        ("Details", {"fields": ("description",), "classes": ("collapse",)}),
    )
    actions = ("publish", "unpublish")

    PREVIEW_STYLE = "width:96px;aspect-ratio:16/10;object-fit:cover;border-radius:8px;background:#0a0512"

    @admin.display(description="")
    def preview(self, obj):
        if obj.thumbnail_url:
            return format_html('<img src="{}" style="{}">', obj.thumbnail_url, self.PREVIEW_STYLE)
        if obj.video_url:
            return format_html(
                '<video src="{}#t=0.1" muted preload="metadata" style="{}"></video>',
                obj.video_url, self.PREVIEW_STYLE,
            )
        return "—"

    @admin.display(description="media")
    def media_type(self, obj):
        return {"video": "Uploaded video", "youtube": "YouTube", "image": "Image",
                "link": "Link", "none": "—"}[obj.media_kind]

    @admin.action(description="Publish selected projects")
    def publish(self, request, queryset):
        queryset.update(is_published=True)

    @admin.action(description="Unpublish selected projects")
    def unpublish(self, request, queryset):
        queryset.update(is_published=False)


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "subject", "created_at", "is_read")
    list_filter = ("is_read", "created_at")
    list_editable = ("is_read",)
    search_fields = ("name", "email", "subject", "message")
    readonly_fields = ("name", "email", "subject", "message", "created_at")
    date_hierarchy = "created_at"

    def has_add_permission(self, request):
        return False

    def change_view(self, request, object_id, form_url="", extra_context=None):
        ContactMessage.objects.filter(pk=object_id, is_read=False).update(is_read=True)
        return super().change_view(request, object_id, form_url, extra_context)
