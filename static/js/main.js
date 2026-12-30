(function () {
  "use strict";

  function getCookie(name) {
    const cookieStr = document.cookie || "";
    const parts = cookieStr.split(";");
    for (let i = 0; i < parts.length; i += 1) {
      const pair = parts[i].trim();
      if (pair.startsWith(name + "=")) {
        return decodeURIComponent(pair.slice(name.length + 1));
      }
    }
    return "";
  }

  function showAlert(container, type, heading, messages) {
    container.innerHTML = "";
    const alert = document.createElement("div");
    alert.className = "alert alert-" + type + " mb-3";
    alert.setAttribute("role", "alert");

    if (heading) {
      const title = document.createElement("div");
      title.className = "fw-semibold mb-1";
      title.textContent = heading;
      alert.appendChild(title);
    }

    if (Array.isArray(messages) && messages.length > 1) {
      const list = document.createElement("ul");
      list.className = "mb-0 ps-3";
      messages.forEach(function (msg) {
        const li = document.createElement("li");
        li.textContent = msg;
        list.appendChild(li);
      });
      alert.appendChild(list);
    } else if (messages && messages.length === 1) {
      const p = document.createElement("div");
      p.textContent = messages[0];
      alert.appendChild(p);
    }

    container.appendChild(alert);
  }

  function formatErrors(errorsObj) {
    const list = [];
    if (!errorsObj || typeof errorsObj !== "object") {
      return ["Please check the form fields and try again."];
    }
    Object.keys(errorsObj).forEach(function (field) {
      const label =
        field === "__all__"
          ? ""
          : field.replace(/_/g, " ").replace(/\b\w/g, function (c) {
              return c.toUpperCase();
            }) + ": ";
      const msgs = Array.isArray(errorsObj[field]) ? errorsObj[field] : [errorsObj[field]];
      msgs.forEach(function (msg) {
        list.push(label + String(msg));
      });
    });
    return list.length ? list : ["Please check the form fields and try again."];
  }

  // 1. Sticky navbar style & auto-close mobile collapse on link click
  const navbar = document.querySelector(".nlij-navbar");
  const navCollapse = document.getElementById("mainNav");
  if (navbar) {
    const handleScroll = function () {
      navbar.classList.toggle("scrolled", window.scrollY > 36);
    };
    handleScroll();
    window.addEventListener("scroll", handleScroll, { passive: true });
  }
  if (navCollapse && window.bootstrap) {
    navCollapse.querySelectorAll("a.nav-link, a.btn").forEach(function (link) {
      link.addEventListener("click", function () {
        if (window.getComputedStyle(navCollapse).display !== "none" && navCollapse.classList.contains("show")) {
          const instance = window.bootstrap.Collapse.getOrCreateInstance(navCollapse);
          instance.hide();
        }
      });
    });
  }

  // 2. Announcement category filtering
  const filterBtns = document.querySelectorAll("[data-filter-btn]");
  const filterItems = document.querySelectorAll("[data-category]");
  const emptyFilterState = document.getElementById("events-filter-empty");
  if (filterBtns.length && filterItems.length) {
    filterBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        const target = btn.getAttribute("data-filter-btn");
        filterBtns.forEach(function (b) {
          b.classList.remove("active");
          b.setAttribute("aria-pressed", "false");
        });
        btn.classList.add("active");
        btn.setAttribute("aria-pressed", "true");

        let visibleCount = 0;
        filterItems.forEach(function (item) {
          const match = target === "all" || item.getAttribute("data-category") === target;
          item.classList.toggle("d-none", !match);
          if (match) visibleCount += 1;
        });

        if (emptyFilterState) {
          emptyFilterState.classList.toggle("d-none", visibleCount > 0);
        }
      });
    });
  }

  // 3. Gallery Lightbox Modal (supports grouped albums and standalone photos)
  const galleryTriggers = Array.from(document.querySelectorAll("[data-album-key]"));
  const lightboxEl = document.getElementById("galleryLightbox");
  const albumsDataEl = document.getElementById("galleryAlbumsData");
  if (galleryTriggers.length && lightboxEl && albumsDataEl && window.bootstrap) {
    let albumsData = {};
    try {
      albumsData = JSON.parse(albumsDataEl.textContent || "{}");
    } catch (_err) {
      albumsData = {};
    }

    const lightboxModal = window.bootstrap.Modal.getOrCreateInstance(lightboxEl);
    const imgEl = document.getElementById("lightboxImage");
    const albumEl = document.getElementById("lightboxAlbum");
    const titleEl = document.getElementById("lightboxTitle");
    const captionEl = document.getElementById("lightboxCaption");
    const counterEl = document.getElementById("lightboxCounter");
    const prevBtn = document.getElementById("lightboxPrev");
    const nextBtn = document.getElementById("lightboxNext");
    let activeSlides = [];
    let currentIndex = 0;

    const showSlide = function (idx) {
      if (!activeSlides.length) return;
      currentIndex = (idx + activeSlides.length) % activeSlides.length;
      const slide = activeSlides[currentIndex];
      imgEl.src = slide.src || "";
      imgEl.alt = slide.title || "Church gallery photo";
      titleEl.textContent = slide.title || "Photo";
      captionEl.textContent = slide.caption || "";
      if (albumEl) {
        const albumName = slide.album || "";
        albumEl.textContent = albumName;
        albumEl.classList.toggle("d-none", !albumName);
      }
      if (counterEl) {
        counterEl.textContent = activeSlides.length > 1
          ? (currentIndex + 1) + " / " + activeSlides.length
          : "";
      }
      if (prevBtn) prevBtn.classList.toggle("invisible", activeSlides.length <= 1);
      if (nextBtn) nextBtn.classList.toggle("invisible", activeSlides.length <= 1);
    };

    const openTrigger = function (trigger) {
      const key = trigger.getAttribute("data-album-key") || "";
      const startIdx = parseInt(trigger.getAttribute("data-gallery-index") || "0", 10) || 0;
      activeSlides = Array.isArray(albumsData[key]) ? albumsData[key] : [];
      if (!activeSlides.length) return;
      showSlide(startIdx);
      lightboxModal.show();
    };

    galleryTriggers.forEach(function (trigger) {
      trigger.addEventListener("click", function () {
        openTrigger(trigger);
      });
      trigger.addEventListener("keydown", function (e) {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          openTrigger(trigger);
        }
      });
    });

    if (prevBtn) {
      prevBtn.addEventListener("click", function () {
        showSlide(currentIndex - 1);
      });
    }
    if (nextBtn) {
      nextBtn.addEventListener("click", function () {
        showSlide(currentIndex + 1);
      });
    }
    lightboxEl.addEventListener("keydown", function (e) {
      if (activeSlides.length <= 1) return;
      if (e.key === "ArrowLeft") showSlide(currentIndex - 1);
      if (e.key === "ArrowRight") showSlide(currentIndex + 1);
    });
  }

  // 4. Prayer Request Anonymous toggle
  const anonToggle = document.getElementById("prayerAnonymous");
  const personalFieldsWrap = document.getElementById("prayerPersonalFields");
  if (anonToggle && personalFieldsWrap) {
    const syncAnon = function () {
      const isAnon = anonToggle.checked;
      personalFieldsWrap.classList.toggle("d-none", isAnon);
      personalFieldsWrap.querySelectorAll("input").forEach(function (input) {
        input.disabled = isAnon;
        if (isAnon) input.value = "";
      });
    };
    syncAnon();
    anonToggle.addEventListener("change", syncAnon);
  }

  // 5. AJAX Submission Helper for Enquiry & Prayer Request forms
  function wireAjaxForm(formId, feedbackId, buildPayload, onSuccessReset) {
    const form = document.getElementById(formId);
    const feedback = document.getElementById(feedbackId);
    if (!form || !feedback) return;

    form.addEventListener("submit", async function (event) {
      event.preventDefault();
      feedback.innerHTML = "";

      const submitBtn = form.querySelector('button[type="submit"]');
      const originalHtml = submitBtn ? submitBtn.innerHTML : "";
      if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.innerHTML =
          '<span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>Sending...';
      }

      try {
        const csrftoken = getCookie("csrftoken") || (form.querySelector('[name="csrfmiddlewaretoken"]') || {}).value || "";
        const payload = buildPayload(form);

        const response = await fetch(form.getAttribute("action"), {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": csrftoken,
          },
          credentials: "same-origin",
          body: JSON.stringify(payload),
        });

        const data = await response.json().catch(function () {
          return {};
        });

        if (response.ok) {
          showAlert(feedback, "success", "Received!", [
            data.message || "Thank you. Your submission has been saved.",
          ]);
          form.reset();
          if (typeof onSuccessReset === "function") onSuccessReset();
        } else if (data.errors) {
          showAlert(feedback, "danger", "Please fix the following:", formatErrors(data.errors));
        } else {
          showAlert(feedback, "danger", "Unable to submit", [
            data.error || "Something went wrong. Please try again.",
          ]);
        }
      } catch (_err) {
        showAlert(feedback, "danger", "Connection error", [
          "Could not reach the server. Please check your connection and try again.",
        ]);
      } finally {
        if (submitBtn) {
          submitBtn.disabled = false;
          submitBtn.innerHTML = originalHtml;
        }
      }
    });
  }

  wireAjaxForm("enquiryForm", "enquiryFeedback", function (form) {
    return {
      name: form.name.value.trim(),
      email: form.email.value.trim(),
      phone: form.phone.value.trim(),
      subject: form.subject.value.trim(),
      message: form.message.value.trim(),
      website: form.website.value,
    };
  });

  wireAjaxForm(
    "prayerForm",
    "prayerFeedback",
    function (form) {
      const isAnon = Boolean(form.is_anonymous && form.is_anonymous.checked);
      return {
        is_anonymous: isAnon,
        is_confidential: Boolean(form.is_confidential && form.is_confidential.checked),
        name: isAnon ? "" : form.name.value.trim(),
        email: isAnon ? "" : form.email.value.trim(),
        phone: isAnon ? "" : form.phone.value.trim(),
        request_text: form.request_text.value.trim(),
        website: form.website.value,
      };
    },
    function () {
      if (anonToggle && personalFieldsWrap) {
        personalFieldsWrap.classList.remove("d-none");
        personalFieldsWrap.querySelectorAll("input").forEach(function (input) {
          input.disabled = false;
        });
      }
    }
  );

  // 6. Click-to-play YouTube sermon player facade
  document.querySelectorAll("[data-youtube-embed]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      const embedBase = btn.getAttribute("data-youtube-embed");
      const title = btn.getAttribute("data-youtube-title") || "Sermon video";
      if (!embedBase) return;
      const sep = embedBase.includes("?") ? "&" : "?";
      const iframe = document.createElement("iframe");
      iframe.src = embedBase + sep + "autoplay=1";
      iframe.title = title;
      iframe.allow =
        "accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share";
      iframe.allowFullscreen = true;
      iframe.loading = "eager";
      iframe.referrerPolicy = "strict-origin-when-cross-origin";
      const parent = btn.parentElement;
      if (parent) {
        parent.innerHTML = "";
        parent.appendChild(iframe);
      }
    });
  });

  // 7. Scroll reveal observer
  const reveals = document.querySelectorAll(".nlij-reveal");
  if (reveals.length && "IntersectionObserver" in window && !window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    const observer = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add("visible");
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.12 }
    );
    reveals.forEach(function (el) {
      observer.observe(el);
    });
  } else {
    reveals.forEach(function (el) {
      el.classList.add("visible");
    });
  }
})();
