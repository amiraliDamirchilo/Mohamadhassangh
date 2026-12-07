import re
from urllib.parse import parse_qs, urlparse

from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models

VIDEO_EXTENSIONS = ["mp4", "webm", "mov", "m4v"]

ACCENT_HELP = "Wrap words in *asterisks* to show them in the purple gradient."


# --------------------------------------------------------------------------
# Site-wide editable text (a single row)
# --------------------------------------------------------------------------
class SiteContent(models.Model):
    """All the editable copy on the home page. Only one row ever exists."""

    # Branding / SEO
    page_title = models.CharField(
        max_length=150, default="m.aghababaei — I Design. I Animate. I Elevate Brands."
    )
    meta_description = models.CharField(
        max_length=300,
        blank=True,
        default="Designer and video editor helping brands stand out with bold visuals, "
        "smooth animations, and next-level video content.",
    )
    logo_initials = models.CharField(max_length=4, default="MA")
    brand_name = models.CharField("brand name (line 1)", max_length=60, default="m.")
    brand_surname = models.CharField("brand name (line 2)", max_length=60, default="aghababaei")
    nav_cta_text = models.CharField("header button text", max_length=60, default="LET'S WORK TOGETHER")

    # Hero
    hero_badge = models.CharField(max_length=80, default="AVAILABLE FOR FREELANCE")
    hero_line_1 = models.CharField(max_length=60, default="I DESIGN.")
    hero_line_2 = models.CharField(max_length=60, default="I ANIMATE.")
    hero_line_3 = models.CharField(
        max_length=80, default="I *ELEVATE* BRANDS.", help_text=ACCENT_HELP
    )
    hero_subtitle = models.TextField(
        default="I help brands stand out with bold visuals, smooth animations, "
        "and *next-level* video content.",
        help_text=ACCENT_HELP,
    )
    hero_primary_button = models.CharField(max_length=40, default="VIEW MY WORK")
    hero_secondary_button = models.CharField(max_length=40, default="WATCH REEL")
    hero_image_desktop = models.ImageField(
        "hero image (desktop)",
        upload_to="site/",
        max_length=300,
        blank=True,
        help_text="Optional. Replaces the built-in wide hero picture (landscape, ~1536×1024).",
    )
    hero_image_mobile = models.ImageField(
        "hero image (mobile)",
        upload_to="site/",
        max_length=300,
        blank=True,
        help_text="Optional. Replaces the built-in tall hero picture used on phones/tablets "
        "(portrait, ~941×1672).",
    )
    reel_video = models.FileField(
        "reel video file",
        upload_to="site/",
        max_length=300,
        blank=True,
        validators=[FileExtensionValidator(VIDEO_EXTENSIONS)],
        help_text="Optional video played by the “Watch reel” button.",
    )
    reel_url = models.URLField(
        "reel YouTube link",
        blank=True,
        help_text="Or a YouTube link for the “Watch reel” button. "
        "If neither is set, the button scrolls to the work section.",
    )

    # Marquee strip under the hero
    marquee_items = models.CharField(
        max_length=300,
        default="Video Editing, Motion Graphics, Brand Identity, Social Content, Color Grading, Sound Design",
        help_text="Comma-separated words that scroll under the hero.",
    )

    # About
    about_eyebrow = models.CharField(max_length=40, default="ABOUT ME")
    about_title = models.CharField(
        max_length=150, default="Crafting stories through *motion & design*.", help_text=ACCENT_HELP
    )
    about_body = models.TextField(
        default=(
            "I'm mohamad hassan, a designer and video editor who turns raw ideas into polished, "
            "on-brand visuals. My work sits at the intersection of clean design and fluid motion — "
            "built to make brands feel bigger, sharper, and more alive.\n\n"
            "Over the past three years I've partnered with startups and creators to ship bold "
            "visuals, seamless animations, and next-level video content that actually moves the "
            "needle for their audience."
        ),
        help_text="Leave an empty line between paragraphs.",
    )
    about_card_initials = models.CharField(max_length=4, default="MA")
    about_chip_1 = models.CharField(max_length=40, blank=True, default="Premiere Pro")
    about_chip_2 = models.CharField(max_length=40, blank=True, default="After Effects")
    about_chip_3 = models.CharField(max_length=40, blank=True, default="3+ yrs experience")

    # Services
    services_eyebrow = models.CharField(max_length=40, default="WHAT I DO")
    services_title = models.CharField(
        max_length=150, default="Services built to *elevate* your brand.", help_text=ACCENT_HELP
    )
    services_subtitle = models.TextField(
        blank=True,
        default="From first frame to final export — a full toolkit for brands that want to "
        "look and move differently.",
    )

    # Work
    work_eyebrow = models.CharField(max_length=40, default="SELECTED WORK")
    work_title = models.CharField(
        max_length=150, default="Projects that *speak* for themselves.", help_text=ACCENT_HELP
    )
    work_subtitle = models.TextField(
        blank=True, default="A snapshot of recent brand films, motion pieces, and identity work."
    )
    work_all_label = models.CharField("“All” filter label", max_length=30, default="All")

    # Testimonials
    testimonials_eyebrow = models.CharField(max_length=40, default="TESTIMONIALS")
    testimonials_title = models.CharField(
        max_length=150, default="Trusted by *amazing* brands.", help_text=ACCENT_HELP
    )

    # Contact
    contact_eyebrow = models.CharField(max_length=40, default="GET IN TOUCH")
    contact_title = models.CharField(
        max_length=150, default="Let's build something *bold* together.", help_text=ACCENT_HELP
    )
    contact_subtitle = models.TextField(
        blank=True, default="Have a project in mind? Tell me about it — I usually reply within a day."
    )
    email = models.EmailField(blank=True, default="Mmad2004editor@gmail.com")
    whatsapp = models.CharField(
        max_length=30, blank=True, default="+9893922073733", help_text="Number with country code."
    )
    telegram = models.CharField(
        max_length=60, blank=True, default="MHAG2004", help_text="Username without the @."
    )
    instagram = models.CharField(
        max_length=60, blank=True, default="Cut.graph", help_text="Username without the @."
    )
    form_button_text = models.CharField(max_length=40, default="SEND MESSAGE")
    form_success_message = models.CharField(
        max_length=200, default="Thanks! Your message has been noted — I'll get back to you soon."
    )

    # Footer
    footer_name = models.CharField(max_length=60, default="mohamadhassan")
    footer_surname = models.CharField(max_length=60, default="aghababaei")
    footer_credit = models.CharField(max_length=120, blank=True, default="Designed by Amirali damirchilo")

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "website text"
        verbose_name_plural = "website text"

    def __str__(self):
        return "Website text"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        pass  # the singleton is never deleted

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    @property
    def about_paragraphs(self):
        return [p.strip() for p in re.split(r"\n\s*\n", self.about_body) if p.strip()]

    @property
    def marquee_list(self):
        return [m.strip() for m in self.marquee_items.split(",") if m.strip()]

    @property
    def about_chips(self):
        return [c for c in (self.about_chip_1, self.about_chip_2, self.about_chip_3) if c]

    @property
    def whatsapp_digits(self):
        return re.sub(r"\D", "", self.whatsapp)

    @property
    def reel_youtube_id(self):
        return extract_youtube_id(self.reel_url)


class OrderedModel(models.Model):
    order = models.PositiveIntegerField(default=0, help_text="Lower numbers appear first.")

    class Meta:
        abstract = True
        ordering = ["order", "id"]


class Stat(OrderedModel):
    site = models.ForeignKey(SiteContent, on_delete=models.CASCADE, related_name="stats")
    value = models.PositiveIntegerField()
    suffix = models.CharField(max_length=5, blank=True, default="+")
    label = models.CharField(max_length=40)

    class Meta(OrderedModel.Meta):
        verbose_name = "hero stat"

    def __str__(self):
        return f"{self.value}{self.suffix} {self.label}"


class Skill(OrderedModel):
    site = models.ForeignKey(SiteContent, on_delete=models.CASCADE, related_name="skills")
    name = models.CharField(max_length=40)

    class Meta(OrderedModel.Meta):
        verbose_name = "skill tag"

    def __str__(self):
        return self.name


class Service(OrderedModel):
    ICON_CHOICES = [
        ("video", "Video camera"),
        ("motion", "Clock / motion"),
        ("star", "Star"),
        ("screen", "Screen"),
        ("pen", "Pen"),
        ("layers", "Layers"),
        ("color", "Color palette"),
        ("sound", "Sound wave"),
    ]
    title = models.CharField(max_length=60)
    description = models.TextField()
    icon = models.CharField(max_length=20, choices=ICON_CHOICES, default="video")
    is_active = models.BooleanField("visible", default=True)

    def __str__(self):
        return self.title


class Testimonial(OrderedModel):
    name = models.CharField(max_length=60)
    role = models.CharField("role / company", max_length=80)
    quote = models.TextField()
    rating = models.PositiveSmallIntegerField(
        default=5, choices=[(i, "★" * i) for i in range(1, 6)]
    )
    is_active = models.BooleanField("visible", default=True)

    def __str__(self):
        return f"{self.name} — {self.role}"

    @property
    def initials(self):
        return "".join(w[0] for w in self.name.split()[:2]).upper()


# --------------------------------------------------------------------------
# Portfolio
# --------------------------------------------------------------------------
class Category(OrderedModel):
    name = models.CharField(max_length=50, unique=True)
    slug = models.SlugField(max_length=60, unique=True, allow_unicode=True)

    class Meta(OrderedModel.Meta):
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name


YOUTUBE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")


def extract_youtube_id(value):
    """Accept a bare video id or any common YouTube URL and return the id."""
    value = (value or "").strip()
    if not value:
        return ""
    if YOUTUBE_ID_RE.match(value):
        return value
    url = urlparse(value if "//" in value else "https://" + value)
    host = (url.hostname or "").lower().removeprefix("www.").removeprefix("m.")
    candidate = ""
    if host == "youtu.be":
        candidate = url.path.lstrip("/").split("/")[0]
    elif host.endswith("youtube.com") or host.endswith("youtube-nocookie.com"):
        if url.path == "/watch":
            candidate = parse_qs(url.query).get("v", [""])[0]
        else:
            parts = [p for p in url.path.split("/") if p]
            if len(parts) >= 2 and parts[0] in ("shorts", "embed", "live", "v"):
                candidate = parts[1]
    return candidate if YOUTUBE_ID_RE.match(candidate) else ""


class Project(OrderedModel):
    LAYOUT_LANDSCAPE = "landscape"
    LAYOUT_VERTICAL = "vertical"
    LAYOUT_CHOICES = [
        (LAYOUT_LANDSCAPE, "Landscape (16:9 video)"),
        (LAYOUT_VERTICAL, "Vertical (short / reel)"),
    ]

    title = models.CharField(max_length=100)
    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL, null=True, blank=True, related_name="projects"
    )
    layout = models.CharField(max_length=10, choices=LAYOUT_CHOICES, default=LAYOUT_LANDSCAPE)
    video = models.FileField(
        "video file",
        upload_to="projects/videos/",
        max_length=300,
        blank=True,
        validators=[FileExtensionValidator(VIDEO_EXTENSIONS)],
        help_text="Upload an MP4 / WebM / MOV video. Large files upload straight to Vercel Blob "
        "with a progress bar.",
    )
    youtube_url = models.CharField(
        "YouTube link or video ID",
        max_length=200,
        blank=True,
        help_text="Or paste any YouTube link (watch, youtu.be, shorts) or just the 11-character ID.",
    )
    thumbnail = models.ImageField(
        "cover image",
        upload_to="projects/images/",
        max_length=300,
        blank=True,
        help_text="Optional for videos (YouTube's thumbnail or the video's first frame is used "
        "otherwise). On its own, it makes an image project that opens full-size.",
    )
    external_url = models.URLField(
        "external link",
        blank=True,
        help_text="Optional. Used when there is no YouTube video (e.g. Behance, Instagram).",
    )
    description = models.TextField(blank=True)
    is_published = models.BooleanField("published", default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

    def clean(self):
        if self.youtube_url and not extract_youtube_id(self.youtube_url):
            raise ValidationError({"youtube_url": "This doesn't look like a valid YouTube link or ID."})
        if self.youtube_url and self.video:
            raise ValidationError("Use either an uploaded video or a YouTube link, not both.")
        if not (self.youtube_url or self.video or self.thumbnail):
            raise ValidationError("Upload a video or an image, or add a YouTube link.")

    @property
    def youtube_id(self):
        return extract_youtube_id(self.youtube_url)

    @property
    def is_vertical(self):
        return self.layout == self.LAYOUT_VERTICAL

    @property
    def video_url(self):
        return self.video.url if self.video else ""

    @property
    def media_kind(self):
        """What happens when the card is clicked: video / youtube / image / link / none."""
        if self.video:
            return "video"
        if self.youtube_id:
            return "youtube"
        if self.thumbnail:
            return "image"
        if self.external_url:
            return "link"
        return "none"

    @property
    def thumbnail_url(self):
        if self.thumbnail:
            return self.thumbnail.url
        if self.youtube_id:
            return f"https://i.ytimg.com/vi/{self.youtube_id}/hqdefault.jpg"
        return ""


class ContactMessage(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    subject = models.CharField(max_length=150, blank=True)
    message = models.TextField(max_length=5000)
    is_read = models.BooleanField("read", default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} <{self.email}>"
