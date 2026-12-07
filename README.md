# m.aghababaei — portfolio site (Django)

## Run locally

```bash
pip install -r requirements.txt
python manage.py migrate          # creates the DB and loads the current site content
python manage.py createsuperuser  # your admin login
python manage.py runserver
```

- Site: http://127.0.0.1:8000/
- Admin: http://127.0.0.1:8000/admin/

## What you can edit in the admin

| Admin page | What it controls |
|---|---|
| **Website text** | Every heading, paragraph, button label, contact detail, and footer text, plus the hero stats and skill tags |
| **Projects** | Portfolio items: title, category, YouTube link (any format), optional thumbnail upload, landscape/vertical layout, published flag, order |
| **Categories** | The filter tabs above the work grid |
| **Services** / **Testimonials** | The cards in those sections (with show/hide and ordering) |
| **Contact messages** | Submissions from the contact form |

Tip: in any title field, wrap words in `*asterisks*` to show them in the purple gradient.

## Uploads (Vercel Blob)

Images and videos uploaded in the admin are stored in **Vercel Blob** when
`BLOB_READ_WRITE_TOKEN` is set (in `.env` locally — see `.env.example`).
The store must be **public** so visitors can load the files.

- Videos and images go **straight from your browser to Blob** (chunked for big
  files, with a progress bar), so there is no server upload-size limit.
- Portrait videos automatically set the project layout to "Vertical".
- Replacing or deleting a file in the admin also deletes it from Blob.
- Without a token, uploads are saved to the local `media/` folder instead.

Project media options: upload a video, paste a YouTube link, or upload just an
image (opens full-size). The cover image is optional for videos.

## Production

Set these environment variables, then run `python manage.py collectstatic`:

```
DJANGO_DEBUG=0
DJANGO_SECRET_KEY=<long random string>
DJANGO_ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com
DJANGO_CSRF_TRUSTED_ORIGINS=https://yourdomain.com,https://www.yourdomain.com
BLOB_READ_WRITE_TOKEN=<your Vercel Blob read-write token>
```

Static files are served by WhiteNoise; uploads are served by Vercel Blob's CDN.
