from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Category, ContactMessage, Project, SiteContent, extract_youtube_id


class YoutubeIdTests(TestCase):
    def test_extracts_from_common_formats(self):
        for value in (
            "NzMDpCKM2hQ",
            "https://www.youtube.com/watch?v=NzMDpCKM2hQ&t=10s",
            "https://youtu.be/NzMDpCKM2hQ",
            "youtube.com/shorts/NzMDpCKM2hQ",
            "https://www.youtube.com/embed/NzMDpCKM2hQ",
        ):
            self.assertEqual(extract_youtube_id(value), "NzMDpCKM2hQ", value)

    def test_rejects_garbage(self):
        self.assertEqual(extract_youtube_id("https://example.com/watch?v=NzMDpCKM2hQ"), "")
        self.assertEqual(extract_youtube_id("not a link"), "")


class HomePageTests(TestCase):
    def test_renders_seeded_content(self):
        res = self.client.get(reverse("portfolio:home"))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "I DESIGN.")
        self.assertContains(res, '<span class="accent">ELEVATE</span>', html=False)
        self.assertContains(res, 'data-video="NzMDpCKM2hQ"')
        self.assertContains(res, 'data-filter="social-content"')
        self.assertContains(res, "Sara Sadeghi")

    def test_text_edits_show_up(self):
        site = SiteContent.load()
        site.hero_line_1 = "I EDIT."
        site.save()
        self.assertContains(self.client.get("/"), "I EDIT.")

    def test_accent_markup_is_escaped(self):
        site = SiteContent.load()
        site.about_title = "<script>x</script> *safe*"
        site.save()
        res = self.client.get("/")
        self.assertNotContains(res, "<script>x</script>")
        self.assertContains(res, '<span class="accent">safe</span>', html=False)

    def test_unpublished_projects_hidden(self):
        cat = Category.objects.create(name="Hidden", slug="hidden")
        Project.objects.create(title="Secret", category=cat, youtube_url="abcdefghijk", is_published=False)
        res = self.client.get("/")
        self.assertNotContains(res, "Secret")
        self.assertNotContains(res, 'data-filter="hidden"')


class ContactTests(TestCase):
    def test_valid_message_is_stored(self):
        res = self.client.post(reverse("portfolio:contact"), {
            "name": "A", "email": "a@example.com", "subject": "Hi", "message": "Hello",
        })
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.json()["ok"])
        self.assertEqual(ContactMessage.objects.count(), 1)

    def test_invalid_message_rejected(self):
        res = self.client.post(reverse("portfolio:contact"), {"name": "", "email": "bad", "message": ""})
        self.assertEqual(res.status_code, 400)
        self.assertEqual(ContactMessage.objects.count(), 0)

    def test_honeypot_drops_spam(self):
        self.client.post(reverse("portfolio:contact"), {
            "name": "Bot", "email": "b@example.com", "message": "spam", "website": "http://x",
        })
        self.assertEqual(ContactMessage.objects.count(), 0)


class AdminTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_superuser("admin", "admin@example.com", "pw")
        self.client.force_login(user)

    def test_admin_pages_load(self):
        for name in ("project", "category", "service", "testimonial", "contactmessage"):
            res = self.client.get(reverse(f"admin:portfolio_{name}_changelist"))
            self.assertEqual(res.status_code, 200, name)
        res = self.client.get(reverse("admin:portfolio_sitecontent_changelist"), follow=True)
        self.assertContains(res, "Hero")

    def test_project_requires_media(self):
        res = self.client.post(reverse("admin:portfolio_project_add"), {
            "title": "No media", "layout": "landscape", "order": 0, "is_published": "on",
        })
        self.assertContains(res, "Upload a video or an image, or add a YouTube link.")


# --------------------------------------------------------------------------
# Vercel Blob
# --------------------------------------------------------------------------
import base64  # noqa: E402
import hashlib  # noqa: E402
import hmac  # noqa: E402
import json  # noqa: E402
from unittest import mock  # noqa: E402

from django.core.files.uploadedfile import SimpleUploadedFile  # noqa: E402
from django.test import override_settings  # noqa: E402

from . import blob  # noqa: E402

FAKE_TOKEN = "vercel_blob_rw_TestStore123_secretsecret"
BLOB_SETTINGS = dict(
    BLOB_READ_WRITE_TOKEN=FAKE_TOKEN,
    STORAGES={
        "default": {"BACKEND": "portfolio.storage.VercelBlobStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    },
)


@override_settings(**BLOB_SETTINGS)
class BlobClientTests(TestCase):
    def test_public_url(self):
        self.assertEqual(
            blob.public_url("projects/videos/a b.mp4"),
            "https://teststore123.public.blob.vercel-storage.com/projects/videos/a%20b.mp4",
        )

    def test_client_token_matches_sdk_format(self):
        token = blob.generate_client_token("projects/videos/x.mp4", ["video/*"], 1000)
        prefix = "vercel_blob_client_TestStore123_"
        self.assertTrue(token.startswith(prefix))
        signature, payload = base64.b64decode(token[len(prefix):]).decode().split(".", 1)
        expected = hmac.new(FAKE_TOKEN.encode(), payload.encode(), hashlib.sha256).hexdigest()
        self.assertEqual(signature, expected)
        data = json.loads(base64.b64decode(payload))
        self.assertEqual(data["pathname"], "projects/videos/x.mp4")
        self.assertEqual(data["allowedContentTypes"], ["video/*"])
        self.assertEqual(data["maximumSizeInBytes"], 1000)

    def test_storage_uploads_and_deletes(self):
        with mock.patch.object(blob, "put", return_value={"pathname": "projects/images/c-XYZ.png"}) as put, \
                mock.patch.object(blob, "delete") as delete:
            cat = Category.objects.create(name="Img", slug="img")
            project = Project.objects.create(
                title="Pic", category=cat,
                thumbnail=SimpleUploadedFile("c.png", b"\x89PNG fake", content_type="image/png"),
            )
            self.assertEqual(put.call_args.args[0], "projects/images/c.png")
            self.assertEqual(put.call_args.kwargs["content_type"], "image/png")
            self.assertEqual(project.thumbnail.name, "projects/images/c-XYZ.png")
            self.assertIn("teststore123.public.blob.vercel-storage.com", project.thumbnail.url)

            project.delete()  # file is removed from Blob too
            delete.assert_called_once_with(
                "https://teststore123.public.blob.vercel-storage.com/projects/images/c-XYZ.png"
            )

    def test_homepage_renders_uploaded_video_and_image_projects(self):
        cat = Category.objects.create(name="Up", slug="up")
        Project.objects.create(title="Clip", category=cat, video="projects/videos/clip-1.mp4", order=0)
        Project.objects.create(title="Still", category=cat, thumbnail="projects/images/still-1.jpg", order=0)
        res = self.client.get("/")
        self.assertContains(res, 'data-video-src="https://teststore123.public.blob.vercel-storage.com/projects/videos/clip-1.mp4"')
        self.assertContains(res, 'data-image="https://teststore123.public.blob.vercel-storage.com/projects/images/still-1.jpg"')


@override_settings(**BLOB_SETTINGS)
class BlobAdminTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser("admin", "admin@example.com", "pw")
        self.client.force_login(self.user)
        self.token_url = reverse("admin:portfolio_blob_upload_token")

    def test_token_endpoint(self):
        res = self.client.post(self.token_url, json.dumps({
            "field": "portfolio.project.video", "filename": "../My Clip!.MP4",
        }), content_type="application/json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["pathname"], "projects/videos/my_clip.mp4")
        self.assertTrue(res.json()["clientToken"].startswith("vercel_blob_client_TestStore123_"))

    def test_token_endpoint_rejects_unknown_fields_and_anonymous(self):
        res = self.client.post(self.token_url, json.dumps({"field": "auth.user.password", "filename": "x"}),
                               content_type="application/json")
        self.assertEqual(res.status_code, 400)
        self.client.logout()
        res = self.client.post(self.token_url, "{}", content_type="application/json")
        self.assertEqual(res.status_code, 302)  # redirected to admin login

    def _post_project(self, video_pathname):
        return self.client.post(reverse("admin:portfolio_project_add"), {
            "title": "Uploaded", "layout": "landscape", "order": 0, "is_published": "on",
            "video__blob": video_pathname,
        })

    def test_admin_saves_direct_upload(self):
        with mock.patch("portfolio.admin_blob._blob_exists", return_value=True):
            res = self._post_project("projects/videos/my_clip-AbC.mp4")
        self.assertEqual(res.status_code, 302, res.content[:2000])
        self.assertEqual(Project.objects.get(title="Uploaded").video.name, "projects/videos/my_clip-AbC.mp4")

    def test_admin_rejects_foreign_pathname(self):
        with mock.patch("portfolio.admin_blob._blob_exists", return_value=True):
            res = self._post_project("site/../secret.mp4")
        self.assertEqual(res.status_code, 200)
        self.assertFalse(Project.objects.filter(title="Uploaded").exists())
