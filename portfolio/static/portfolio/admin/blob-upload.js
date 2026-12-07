/* Direct browser -> Vercel Blob uploads for admin file fields.
   Needs vercel-blob-client.js (bundled @vercel/blob/client, exposes window.VercelBlob). */
(function () {
  "use strict";

  const MULTIPART_OVER = 8 * 1024 * 1024; // use chunked uploads above 8 MB
  let activeUploads = 0;

  function csrfToken() {
    const input = document.querySelector("input[name=csrfmiddlewaretoken]");
    if (input) return input.value;
    const m = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
    return m ? decodeURIComponent(m[1]) : "";
  }

  function formatSize(bytes) {
    if (bytes > 1024 * 1024 * 1024) return (bytes / 1024 / 1024 / 1024).toFixed(2) + " GB";
    if (bytes > 1024 * 1024) return (bytes / 1024 / 1024).toFixed(1) + " MB";
    return Math.max(1, Math.round(bytes / 1024)) + " KB";
  }

  function setSaving(disabled) {
    document.querySelectorAll('#content-main form input[type=submit]').forEach((b) => {
      b.disabled = disabled;
      b.style.opacity = disabled ? ".5" : "";
    });
  }

  function guessLayout(videoEl) {
    // Projects: switch the "layout" select to vertical for portrait videos.
    const layout = document.getElementById("id_layout");
    if (!layout || !videoEl.videoWidth) return;
    layout.value = videoEl.videoHeight > videoEl.videoWidth ? "vertical" : "landscape";
    layout.dispatchEvent(new Event("change", { bubbles: true }));
  }

  function init(box) {
    const fileInput = box.querySelector("input[type=file]");
    const hidden = box.querySelector('input[type=hidden][name$="__blob"]');
    const status = box.querySelector(".blob-status");
    const bar = status.querySelector(".blob-bar span");
    const text = status.querySelector("p");
    const preview = box.querySelector(".blob-preview");
    const kind = box.dataset.kind;

    function show(msg, state, pct) {
      status.hidden = false;
      status.dataset.state = state;
      text.textContent = msg;
      if (pct !== undefined) bar.style.width = pct + "%";
    }

    function showPreview(src) {
      preview.replaceChildren();
      const el = document.createElement(kind === "image" ? "img" : "video");
      el.src = src;
      if (kind === "video") {
        el.controls = true;
        el.muted = true;
        el.playsInline = true;
        el.preload = "metadata";
        el.addEventListener("loadedmetadata", () => guessLayout(el), { once: true });
      }
      preview.appendChild(el);
    }

    fileInput.addEventListener("change", async () => {
      const file = fileInput.files && fileInput.files[0];
      if (!file) return;

      const expected = kind === "image" ? "image/" : "video/";
      if (!file.type.startsWith(expected)) {
        show(`Please choose ${kind === "image" ? "an image" : "a video"} file.`, "error", 0);
        fileInput.value = "";
        return;
      }

      // Preview the local file immediately.
      showPreview(URL.createObjectURL(file));
      // Uncheck "Clear" if the admin had ticked it.
      const clear = box.querySelector("input[type=checkbox][name$='-clear']");
      if (clear) clear.checked = false;

      activeUploads++;
      setSaving(true);
      show(`Preparing upload of ${file.name} (${formatSize(file.size)})…`, "uploading", 0);

      try {
        const tokenRes = await fetch(box.dataset.tokenUrl, {
          method: "POST",
          credentials: "same-origin",
          headers: { "Content-Type": "application/json", "X-CSRFToken": csrfToken() },
          body: JSON.stringify({ field: box.dataset.field, filename: file.name }),
        });
        const tokenData = await tokenRes.json().catch(() => ({}));
        if (!tokenRes.ok || !tokenData.clientToken) {
          throw new Error(tokenData.error || "Could not get an upload token.");
        }

        const result = await window.VercelBlob.put(tokenData.pathname, file, {
          access: "public",
          token: tokenData.clientToken,
          contentType: file.type,
          multipart: file.size > MULTIPART_OVER,
          onUploadProgress: (p) => show(`Uploading ${file.name}… ${Math.floor(p.percentage)}%`, "uploading", p.percentage),
        });

        hidden.value = result.pathname;
        fileInput.value = ""; // the file is already in Blob; don't send it to Django
        show(`Uploaded ${file.name} (${formatSize(file.size)}). Click “Save” to keep it.`, "done", 100);
      } catch (err) {
        hidden.value = "";
        fileInput.value = "";
        show(`Upload failed: ${err && err.message ? err.message : err}`, "error", 0);
      } finally {
        activeUploads--;
        if (activeUploads === 0) setSaving(false);
      }
    });
  }

  window.addEventListener("beforeunload", (e) => {
    if (activeUploads > 0) { e.preventDefault(); e.returnValue = ""; }
  });

  document.addEventListener("DOMContentLoaded", () => {
    if (!window.VercelBlob) return; // fall back to normal uploads
    document.querySelectorAll(".blob-upload").forEach(init);
  });
})();
