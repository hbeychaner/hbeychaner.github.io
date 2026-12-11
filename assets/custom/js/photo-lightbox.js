/* Native <dialog> lightbox with keyboard and backdrop dismissal for /photography/ */
(function () {
    "use strict";

    const dialog = document.getElementById("photo-lightbox");
    const imgEl = document.getElementById("lightbox-img");
    const titleEl = document.getElementById("lightbox-title");
    const metaEl = document.getElementById("lightbox-meta");
    const captionEl = document.getElementById("lightbox-caption");
    const closeBtn = document.getElementById("lightbox-close");
    const prevBtn = document.getElementById("lightbox-prev");
    const nextBtn = document.getElementById("lightbox-next");
    const triggers = Array.from(document.querySelectorAll("[data-lightbox-src]"));

    if (!dialog || !imgEl || triggers.length === 0) {
        return;
    }

    let currentIdx = 0;

    function showIndex(idx) {
        currentIdx = (idx + triggers.length) % triggers.length;
        const btn = triggers[currentIdx];
        imgEl.src = btn.dataset.lightboxSrc || "";
        imgEl.alt = btn.dataset.lightboxTitle || "";
        if (titleEl) {
            titleEl.textContent = btn.dataset.lightboxTitle || "";
        }
        if (metaEl) {
            metaEl.textContent = btn.dataset.lightboxMeta || "";
        }
        if (captionEl) {
            captionEl.textContent = btn.dataset.lightboxCaption || "";
        }
    }

    triggers.forEach((btn, idx) => {
        btn.addEventListener("click", function () {
            showIndex(idx);
            dialog.showModal();
        });
    });

    if (closeBtn) {
        closeBtn.addEventListener("click", () => dialog.close());
    }
    if (prevBtn) {
        prevBtn.addEventListener("click", () => showIndex(currentIdx - 1));
    }
    if (nextBtn) {
        nextBtn.addEventListener("click", () => showIndex(currentIdx + 1));
    }

    dialog.addEventListener("click", function (ev) {
        if (ev.target === dialog) {
            dialog.close();
        }
    });

    dialog.addEventListener("keydown", function (ev) {
        if (ev.key === "ArrowLeft") {
            ev.preventDefault();
            showIndex(currentIdx - 1);
        } else if (ev.key === "ArrowRight") {
            ev.preventDefault();
            showIndex(currentIdx + 1);
        }
    });
})();
