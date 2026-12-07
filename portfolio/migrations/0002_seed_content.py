"""Load the content that used to be hard-coded in index.html."""

from django.db import migrations

STATS = [(3, "+", "YEARS EXP."), (100, "+", "PROJECTS"), (20, "+", "CLIENTS")]

SKILLS = ["Premiere Pro", "After Effects", "Photoshop", "Illustrator", "Brand Identity"]

SERVICES = [
    ("Video Editing", "video",
     "Sharp, story-driven edits with pacing and sound design that keep viewers watching till the last frame."),
    ("Motion Graphics", "motion",
     "Kinetic type, logo stings, and animated UI elements that give every project a signature feel."),
    ("Brand Identity", "star",
     "Logos, color systems, and visual guidelines that give a brand a consistent, unmistakable look."),
    ("Social Content", "screen",
     "Scroll-stopping reels, shorts, and carousels tailored to how each platform actually gets watched."),
]

TESTIMONIALS = [
    ("Sara Sadeghi", "Founder, SaaSonic",
     "mohamadhassan turned our launch footage into something that actually stopped people "
     "scrolling. Fast turnaround, sharp instincts."),
    ("Reza Moradi", "CEO, Visionary",
     "Our whole rebrand finally feels cohesive. The motion work he added to our deck alone "
     "paid for the project."),
    ("Leila Nasseri", "Marketing Lead, Lumora",
     "Reliable, creative, and genuinely fun to work with. Our social numbers jumped after the "
     "first reel series."),
]

CATEGORIES = [("Brand Film", "brand-film"), ("Motion Design", "motion-design"),
              ("Social Content", "social-content")]

PROJECTS = [
    ("NzMDpCKM2hQ", "brand-film", "Video 01", "landscape"),
    ("VKAyLvWqmiE", "motion-design", "Video 02", "landscape"),
    ("OI1iJLWPHGc", "brand-film", "Video 03", "landscape"),
    ("941mKBW8g3g", "social-content", "Video 04", "vertical"),
    ("uWFW8zbV8z4", "social-content", "Video 05", "vertical"),
    ("gOrN0cUXKzk", "social-content", "Video 06", "vertical"),
    ("KqLI1HdbfKI", "social-content", "Video 07", "vertical"),
    ("bEuZFd9uvfE", "social-content", "Video 08", "vertical"),
    ("o72R2HZQUBw", "social-content", "Video 09", "vertical"),
    ("VQoSUpAIp1k", "social-content", "Video 10", "vertical"),
]


def seed(apps, schema_editor):
    SiteContent = apps.get_model("portfolio", "SiteContent")
    Stat = apps.get_model("portfolio", "Stat")
    Skill = apps.get_model("portfolio", "Skill")
    Service = apps.get_model("portfolio", "Service")
    Testimonial = apps.get_model("portfolio", "Testimonial")
    Category = apps.get_model("portfolio", "Category")
    Project = apps.get_model("portfolio", "Project")

    site, _ = SiteContent.objects.get_or_create(pk=1)

    for i, (value, suffix, label) in enumerate(STATS):
        Stat.objects.create(site=site, value=value, suffix=suffix, label=label, order=i)
    for i, name in enumerate(SKILLS):
        Skill.objects.create(site=site, name=name, order=i)
    for i, (title, icon, desc) in enumerate(SERVICES):
        Service.objects.create(title=title, icon=icon, description=desc, order=i)
    for i, (name, role, quote) in enumerate(TESTIMONIALS):
        Testimonial.objects.create(name=name, role=role, quote=quote, order=i)

    cats = {}
    for i, (name, slug) in enumerate(CATEGORIES):
        cats[slug] = Category.objects.create(name=name, slug=slug, order=i)
    for i, (vid, slug, title, layout) in enumerate(PROJECTS):
        Project.objects.create(
            title=title, category=cats[slug], layout=layout,
            youtube_url=f"https://www.youtube.com/watch?v={vid}", order=i,
        )


def unseed(apps, schema_editor):
    for name in ("Project", "Category", "Testimonial", "Service", "Skill", "Stat", "SiteContent"):
        apps.get_model("portfolio", name).objects.all().delete()


class Migration(migrations.Migration):
    dependencies = [("portfolio", "0001_initial")]
    operations = [migrations.RunPython(seed, unseed)]
