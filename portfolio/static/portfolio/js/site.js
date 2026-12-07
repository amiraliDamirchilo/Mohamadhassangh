(function () {
  "use strict";

  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const canHover = window.matchMedia("(hover: hover)").matches;

  /* ---------- page load: start hero entrance ---------- */
  const markLoaded = () => document.body.classList.add("loaded");
  if (document.readyState === "complete") requestAnimationFrame(markLoaded);
  else window.addEventListener("load", () => requestAnimationFrame(markLoaded));
  setTimeout(markLoaded, 700); // don't wait forever on slow images

  const yearEl = document.getElementById("year");
  if (yearEl) yearEl.textContent = new Date().getFullYear();

  /* ---------- header, progress bar, parallax (one rAF scroll loop) ---------- */
  const header = document.getElementById("siteHeader");
  const progress = document.getElementById("scrollProgress");
  const blobs = reduceMotion ? [] : Array.from(document.querySelectorAll(".glow-blob"));
  let ticking = false;

  function onScroll() {
    const y = window.scrollY;
    header.classList.toggle("scrolled", y > 20);
    const max = document.documentElement.scrollHeight - window.innerHeight;
    progress.style.transform = `scaleX(${max > 0 ? y / max : 0})`;
    blobs.forEach((blob, i) => {
      const rect = blob.parentElement.getBoundingClientRect();
      const speed = 0.12 + (i % 3) * 0.04;
      blob.style.setProperty("--parallax", `${(-rect.top * speed).toFixed(1)}px`);
    });
    ticking = false;
  }
  window.addEventListener("scroll", () => {
    if (!ticking) { requestAnimationFrame(onScroll); ticking = true; }
  }, { passive: true });
  onScroll();

  /* ---------- mobile menu ---------- */
  const toggle = document.getElementById("menuToggle");
  function setMenu(open) {
    header.classList.toggle("menu-open", open);
    toggle.setAttribute("aria-expanded", String(open));
    toggle.setAttribute("aria-label", open ? "Close menu" : "Open menu");
  }
  toggle.addEventListener("click", () => setMenu(!header.classList.contains("menu-open")));
  document.addEventListener("click", (e) => {
    if (header.classList.contains("menu-open") && !header.contains(e.target)) setMenu(false);
  });

  /* ---------- in-page links ---------- */
  document.querySelectorAll('a[href^="#"]').forEach((link) => {
    link.addEventListener("click", (e) => {
      const target = document.querySelector(link.getAttribute("href"));
      if (!target) return;
      e.preventDefault();
      setMenu(false);
      target.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "start" });
    });
  });

  /* ---------- active nav link ---------- */
  const navLinks = document.querySelectorAll(".nav-link");
  const spy = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (!entry.isIntersecting) return;
      navLinks.forEach((l) => l.classList.toggle("active", l.dataset.target === entry.target.id));
    });
  }, { rootMargin: "-45% 0px -50% 0px" });
  document.querySelectorAll("section[id]").forEach((s) => spy.observe(s));

  /* ---------- reveal on scroll (staggered by --i) ---------- */
  const revealObserver = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (!entry.isIntersecting) return;
      const el = entry.target;
      const i = parseInt(getComputedStyle(el).getPropertyValue("--i"), 10) || 0;
      setTimeout(() => el.classList.add("visible"), reduceMotion ? 0 : i * 90);
      revealObserver.unobserve(el);
    });
  }, { threshold: 0.12, rootMargin: "0px 0px -40px 0px" });
  document.querySelectorAll(".reveal").forEach((el) => revealObserver.observe(el));

  /* ---------- stat counters ---------- */
  const countObserver = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (!entry.isIntersecting) return;
      const el = entry.target;
      const target = parseInt(el.dataset.count, 10) || 0;
      const suffix = el.dataset.suffix || "";
      const numEl = el.querySelector(".num");
      countObserver.unobserve(el);
      if (reduceMotion) { numEl.textContent = target + suffix; return; }
      const start = performance.now();
      const duration = 1500;
      (function tick(now) {
        const p = Math.min((now - start) / duration, 1);
        numEl.textContent = Math.round(target * (1 - Math.pow(1 - p, 3))) + suffix;
        if (p < 1) requestAnimationFrame(tick);
        else el.classList.add("counted");
      })(start);
    });
  }, { threshold: 0.5 });
  document.querySelectorAll(".stat[data-count]").forEach((el) => {
    el.querySelector(".num").textContent = "0" + (el.dataset.suffix || "");
    countObserver.observe(el);
  });

  /* ---------- spotlight cards ---------- */
  if (canHover) {
    document.querySelectorAll(".spotlight").forEach((card) => {
      card.addEventListener("pointermove", (e) => {
        const r = card.getBoundingClientRect();
        card.style.setProperty("--mx", `${e.clientX - r.left}px`);
        card.style.setProperty("--my", `${e.clientY - r.top}px`);
      });
    });
  }

  /* ---------- work filters ---------- */
  const filterBtns = document.querySelectorAll(".filter-btn");
  const groups = document.querySelectorAll(".work-grid[data-group]");
  filterBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      const filter = btn.dataset.filter;
      filterBtns.forEach((b) => {
        const on = b === btn;
        b.classList.toggle("active", on);
        b.setAttribute("aria-selected", String(on));
      });
      groups.forEach((group) => {
        let visible = 0;
        group.querySelectorAll(".work-card").forEach((card) => {
          const show = filter === "*" || card.dataset.category === filter;
          card.classList.toggle("is-hidden", !show);
          card.classList.remove("is-entering");
          if (show) {
            visible++;
            if (!reduceMotion) {
              void card.offsetWidth; // restart animation
              card.style.animationDelay = `${Math.min(visible, 8) * 40}ms`;
              card.classList.add("is-entering");
            }
          }
        });
        group.hidden = visible === 0;
      });
    });
  });

  /* ---------- video modal ---------- */
  const modal = document.getElementById("videoModal");
  const frame = document.getElementById("videoFrame");
  let lastFocus = null;

  function openModal(child, mode) {
    lastFocus = document.activeElement;
    frame.className = "video-modal-frame" + (mode ? " " + mode : "");
    frame.replaceChildren(child);
    modal.hidden = false;
    document.body.classList.add("modal-open");
    modal.querySelector(".video-modal-close").focus();
  }
  function openYouTube(id, title, vertical) {
    const iframe = document.createElement("iframe");
    iframe.src = `https://www.youtube.com/embed/${encodeURIComponent(id)}?autoplay=1&rel=0&modestbranding=1`;
    iframe.title = title || "Video";
    iframe.allow = "accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture";
    iframe.allowFullscreen = true;
    openModal(iframe, vertical ? "vertical" : "");
  }
  function openFile(src, title) {
    const video = document.createElement("video");
    video.src = src;
    video.controls = true;
    video.autoplay = true;
    video.playsInline = true;
    video.setAttribute("aria-label", title || "Video");
    openModal(video, "natural");
  }
  function openImage(src, title) {
    const img = document.createElement("img");
    img.src = src;
    img.alt = title || "";
    openModal(img, "natural");
  }
  function closeVideo() {
    if (modal.hidden) return;
    modal.hidden = true;
    frame.replaceChildren(); // stops playback
    document.body.classList.remove("modal-open");
    if (lastFocus) lastFocus.focus();
  }
  document.querySelectorAll("[data-video]").forEach((el) => {
    el.addEventListener("click", () => openYouTube(el.dataset.video, el.dataset.title, el.dataset.vertical === "1"));
  });
  document.querySelectorAll("[data-video-src]").forEach((el) => {
    el.addEventListener("click", () => openFile(el.dataset.videoSrc, el.dataset.title));
  });
  document.querySelectorAll("[data-image]").forEach((el) => {
    el.addEventListener("click", () => openImage(el.dataset.image, el.dataset.title));
  });

  /* uploaded videos without a cover image: play a muted preview on hover */
  if (canHover && !reduceMotion) {
    document.querySelectorAll(".work-card video.hover-preview").forEach((video) => {
      const card = video.closest(".work-card");
      card.addEventListener("mouseenter", () => { video.play().catch(() => {}); });
      card.addEventListener("mouseleave", () => { video.pause(); });
    });
  }
  modal.querySelectorAll("[data-close]").forEach((el) => el.addEventListener("click", closeVideo));
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") { closeVideo(); setMenu(false); }
  });

  /* ---------- contact form ---------- */
  const form = document.getElementById("contactForm");
  const note = document.getElementById("formNote");
  if (form) {
    const submitBtn = form.querySelector(".form-submit");
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      form.querySelectorAll(".has-error").forEach((f) => f.classList.remove("has-error"));
      note.classList.remove("error");

      const invalid = Array.from(form.querySelectorAll("input[required], textarea[required], input[type=email]"))
        .filter((f) => !f.checkValidity());
      if (invalid.length) {
        invalid.forEach((f) => f.closest(".form-field").classList.add("has-error"));
        note.textContent = "Please fill in your name, a valid email, and a message.";
        note.classList.add("error");
        invalid[0].focus();
        return;
      }

      submitBtn.disabled = true;
      note.textContent = "Sending…";
      try {
        const res = await fetch(form.action, {
          method: "POST",
          body: new FormData(form),
          headers: { "X-Requested-With": "XMLHttpRequest" },
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok || !data.ok) {
          if (data.errors) {
            Object.keys(data.errors).forEach((name) => {
              const field = form.elements[name];
              if (field) field.closest(".form-field").classList.add("has-error");
            });
          }
          throw new Error("rejected");
        }
        note.textContent = data.message || "Thanks! I'll get back to you soon.";
        form.reset();
      } catch (err) {
        note.textContent = "Something went wrong — please try again or email me directly.";
        note.classList.add("error");
      } finally {
        submitBtn.disabled = false;
      }
    });
  }
})();
