from django import forms
from django.db.models import Prefetch
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST

from .models import (
    Category,
    ContactMessage,
    Project,
    Service,
    SiteContent,
    Testimonial,
)


class ContactForm(forms.ModelForm):
    # Honeypot: hidden from people, bots tend to fill it in.
    website = forms.CharField(required=False)

    class Meta:
        model = ContactMessage
        fields = ("name", "email", "subject", "message")


def home(request):
    site = SiteContent.load()
    projects = list(
        Project.objects.filter(is_published=True).select_related("category")
    )
    used_category_ids = {p.category_id for p in projects if p.category_id}
    categories = [c for c in Category.objects.all() if c.pk in used_category_ids]

    context = {
        "site": site,
        "stats": site.stats.all(),
        "skills": site.skills.all(),
        "services": Service.objects.filter(is_active=True),
        "testimonials": Testimonial.objects.filter(is_active=True),
        "categories": categories,
        "landscape_projects": [p for p in projects if not p.is_vertical],
        "vertical_projects": [p for p in projects if p.is_vertical],
    }
    return render(request, "portfolio/index.html", context)


@require_POST
def contact(request):
    form = ContactForm(request.POST)
    if form.data.get("website"):
        return JsonResponse({"ok": True})  # silently drop spam
    if not form.is_valid():
        return JsonResponse({"ok": False, "errors": form.errors}, status=400)
    form.save()
    return JsonResponse({"ok": True, "message": SiteContent.load().form_success_message})
