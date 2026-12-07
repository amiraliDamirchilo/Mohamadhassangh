"""Django storage backend that keeps uploaded files in Vercel Blob.

A file's stored `name` is its Blob pathname (e.g. "projects/clip-AbC123.mp4"),
so the public URL can always be rebuilt from it.
"""

import mimetypes

from django.core.files.base import ContentFile
from django.core.files.storage import Storage
from django.utils.deconstruct import deconstructible

from . import blob


@deconstructible
class VercelBlobStorage(Storage):
    def _save(self, name, content):
        content.seek(0)
        content_type = (
            getattr(content, "content_type", None)
            or getattr(getattr(content, "file", None), "content_type", None)
            or mimetypes.guess_type(name)[0]
            or "application/octet-stream"
        )
        result = blob.put(
            name.replace("\\", "/"),
            content.file if hasattr(content, "file") else content,
            content_type=content_type,
            size=content.size,
        )
        return result["pathname"]

    def _open(self, name, mode="rb"):
        import urllib.request

        with urllib.request.urlopen(self.url(name), timeout=blob.TIMEOUT) as resp:
            return ContentFile(resp.read(), name=name)

    def delete(self, name):
        if name:
            blob.delete(self.url(name))

    def exists(self, name):
        # Blob adds a random suffix to every upload, so names never collide.
        return False

    def url(self, name):
        return blob.public_url(name)

    def size(self, name):
        import urllib.request

        req = urllib.request.Request(self.url(name), method="HEAD")
        with urllib.request.urlopen(req, timeout=blob.TIMEOUT) as resp:
            return int(resp.headers.get("content-length", 0))
