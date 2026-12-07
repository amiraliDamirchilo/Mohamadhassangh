"""
Small Vercel Blob client (server side), mirroring the official @vercel/blob SDK
(v2.9, API version 13):

    put()                 upload bytes or a file object
    delete()              delete one or more blobs by URL
    generate_client_token()  short-lived token so the admin's browser can upload
                          big files (videos) straight to Blob, bypassing Django
    public_url()          URL of a blob from its pathname

Only public stores are supported: visitors must be able to load the files.
"""

import base64
import hashlib
import hmac
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

from django.conf import settings

API_URL = os.environ.get("VERCEL_BLOB_API_URL", "https://vercel.com/api/blob")
API_VERSION = "13"
TIMEOUT = 120


class BlobError(Exception):
    pass


def get_token():
    token = getattr(settings, "BLOB_READ_WRITE_TOKEN", "") or os.environ.get("BLOB_READ_WRITE_TOKEN", "")
    if not token:
        raise BlobError("BLOB_READ_WRITE_TOKEN is not configured.")
    return token


def store_id(token=None):
    # Token format: vercel_blob_rw_<storeId>_<secret>
    parts = (token or get_token()).split("_")
    if len(parts) < 5 or not parts[3]:
        raise BlobError("BLOB_READ_WRITE_TOKEN has an unexpected format.")
    return parts[3]


def public_base_url(token=None):
    return f"https://{store_id(token).lower()}.public.blob.vercel-storage.com/"


def public_url(pathname):
    return public_base_url() + urllib.parse.quote(pathname.lstrip("/"), safe="/")


def pathname_from_url(url):
    base = public_base_url()
    if not url.startswith(base):
        raise BlobError("URL does not belong to this Blob store.")
    return urllib.parse.unquote(url[len(base):].split("?", 1)[0])


def _request(method, path, data=None, headers=None, token=None):
    token = token or get_token()
    req = urllib.request.Request(
        API_URL + path,
        data=data,
        method=method,
        headers={
            "authorization": f"Bearer {token}",
            "x-api-version": API_VERSION,
            "x-vercel-blob-store-id": store_id(token),
            **(headers or {}),
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            body = resp.read()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        raise BlobError(f"Vercel Blob {method} failed ({exc.code}): {detail}") from exc
    except urllib.error.URLError as exc:
        raise BlobError(f"Could not reach Vercel Blob: {exc.reason}") from exc
    return json.loads(body) if body else {}


def put(pathname, body, content_type=None, size=None, add_random_suffix=True):
    """Upload `body` (bytes or a readable file object). Returns the API result dict
    with url, downloadUrl, pathname, contentType, ..."""
    headers = {
        "x-vercel-blob-access": "public",
        "x-add-random-suffix": "1" if add_random_suffix else "0",
    }
    if content_type:
        headers["x-content-type"] = content_type
    if size is not None:
        headers["content-length"] = str(size)
    query = urllib.parse.urlencode({"pathname": pathname})
    return _request("PUT", f"/?{query}", data=body, headers=headers)


def delete(urls):
    urls = [u for u in ([urls] if isinstance(urls, str) else urls) if u]
    if urls:
        _request(
            "POST", "/delete",
            data=json.dumps({"urls": urls}).encode(),
            headers={"content-type": "application/json"},
        )


def generate_client_token(pathname, allowed_content_types=None, maximum_size_in_bytes=None,
                          valid_seconds=300, add_random_suffix=True):
    """Port of generateClientTokenFromReadWriteToken() from @vercel/blob/client."""
    token = get_token()
    payload = {
        "pathname": pathname,
        "addRandomSuffix": add_random_suffix,
        "validUntil": int((time.time() + valid_seconds) * 1000),
    }
    if allowed_content_types:
        payload["allowedContentTypes"] = list(allowed_content_types)
    if maximum_size_in_bytes:
        payload["maximumSizeInBytes"] = int(maximum_size_in_bytes)
    encoded = base64.b64encode(json.dumps(payload, separators=(",", ":")).encode()).decode()
    signature = hmac.new(token.encode(), encoded.encode(), hashlib.sha256).hexdigest()
    secret = base64.b64encode(f"{signature}.{encoded}".encode()).decode()
    return f"vercel_blob_client_{store_id(token)}_{secret}"
