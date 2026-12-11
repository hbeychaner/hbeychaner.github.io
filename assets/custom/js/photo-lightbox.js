/* Horizontal scroll-snap album carousels + album-scoped native <dialog> lightbox */
(function () {
    "use strict";

    const prefersReducedMotion = () =>
        window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    function initCarousel(carousel) {
        const track = carousel.querySelector("[data-carousel-track]");
        const prevBtn = carousel.querySelector('[data-direction="previous"]');
        const nextBtn = carousel.querySelector('[data-direction="next"]');
        const counterEl = carousel.querySelector("[data-carousel-counter]");
        const statusEl = carousel.querySelector("[data-carousel-status]");
        const slides = Array.from(carousel.querySelectorAll(".carousel-slide"));

        if (!track || slides.length === 0) {
            return;
        }

        let currentIdx = 0;
        let lastAnnounced = 0;
        let rafPending = false;
        let settleTimer = null;

        function findNearestIndex() {
            const trackRect = track.getBoundingClientRect();
            const trackCenter = trackRect.left + trackRect.width / 2;
            let bestIdx = 0;
            let bestDist = Infinity;
            for (let i = 0; i < slides.length; i += 1) {
                const rect = slides[i].getBoundingClientRect();
                const slideCenter = rect.left + rect.width / 2;
                const dist = Math.abs(slideCenter - trackCenter);
                if (dist < bestDist) {
                    bestDist = dist;
                    bestIdx = i;
                }
            }
            return bestIdx;
        }

        function updateUi(announce) {
            const idx = findNearestIndex();
            currentIdx = idx;
            if (counterEl) {
                counterEl.textContent = `${idx + 1} / ${slides.length}`;
            }

            const atStart = track.scrollLeft <= 4;
            const atEnd = track.scrollLeft + track.clientWidth >= track.scrollWidth - 4;

            if (prevBtn) {
                const wasFocused = document.activeElement === prevBtn;
                prevBtn.disabled = atStart;
                if (atStart && wasFocused && nextBtn) {
                    nextBtn.focus();
                }
            }
            if (nextBtn) {
                const wasFocused = document.activeElement === nextBtn;
                nextBtn.disabled = atEnd;
                if (atEnd && wasFocused && prevBtn) {
                    prevBtn.focus();
                }
            }

            if (announce && statusEl && idx !== lastAnnounced) {
                lastAnnounced = idx;
                statusEl.textContent = `Slide ${idx + 1} of ${slides.length}`;
            }
        }

        function scrollToSlide(targetIdx) {
            const clamped = Math.max(0, Math.min(slides.length - 1, targetIdx));
            const slide = slides[clamped];
            const trackRect = track.getBoundingClientRect();
            const slideRect = slide.getBoundingClientRect();
            const delta =
                slideRect.left + slideRect.width / 2 - (trackRect.left + trackRect.width / 2);
            track.scrollBy({
                left: delta,
                behavior: prefersReducedMotion() ? "auto" : "smooth",
            });
            currentIdx = clamped;
            if (counterEl) {
                counterEl.textContent = `${clamped + 1} / ${slides.length}`;
            }
        }

        if (prevBtn) {
            prevBtn.addEventListener("click", () => scrollToSlide(currentIdx - 1));
        }
        if (nextBtn) {
            nextBtn.addEventListener("click", () => scrollToSlide(currentIdx + 1));
        }

        const hasScrollEnd = "onscrollend" in window;
        track.addEventListener(
            "scroll",
            () => {
                if (!rafPending) {
                    rafPending = true;
                    window.requestAnimationFrame(() => {
                        rafPending = false;
                        updateUi(false);
                    });
                }
                if (!hasScrollEnd) {
                    window.clearTimeout(settleTimer);
                    settleTimer = window.setTimeout(() => updateUi(true), 150);
                }
            },
            { passive: true }
        );

        if (hasScrollEnd) {
            track.addEventListener("scrollend", () => updateUi(true));
        }

        updateUi(false);
    }

    for (const carousel of document.querySelectorAll("[data-carousel]")) {
        initCarousel(carousel);
    }

    // Album-scoped native <dialog> lightbox
    const dialog = document.getElementById("photo-lightbox");
    const imgEl = document.getElementById("lightbox-img");
    const counterEl = document.getElementById("lightbox-counter");
    const titleEl = document.getElementById("lightbox-title");
    const metaEl = document.getElementById("lightbox-meta");
    const captionEl = document.getElementById("lightbox-caption");
    const closeBtn = document.getElementById("lightbox-close");
    const prevBtn = document.getElementById("lightbox-prev");
    const nextBtn = document.getElementById("lightbox-next");
    const allTriggers = Array.from(document.querySelectorAll("[data-lightbox-src]"));

    if (!dialog || !imgEl || allTriggers.length === 0) {
        return;
    }

    let activeGroup = allTriggers;
    let currentIdx = 0;

    function showIndex(idx) {
        currentIdx = (idx + activeGroup.length) % activeGroup.length;
        const btn = activeGroup[currentIdx];
        imgEl.src = btn.dataset.lightboxSrc || "";
        imgEl.alt = btn.dataset.lightboxTitle || "";
        if (counterEl) {
            const albumName = btn.dataset.lightboxAlbumTitle || "";
            counterEl.textContent = `${albumName} \u00b7 ${currentIdx + 1} / ${activeGroup.length}`;
        }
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

    allTriggers.forEach((btn) => {
        btn.addEventListener("click", function () {
            const albumSlug = btn.dataset.lightboxAlbum || "";
            activeGroup = albumSlug
                ? allTriggers.filter((t) => t.dataset.lightboxAlbum === albumSlug)
                : allTriggers;
            const idx = activeGroup.indexOf(btn);
            showIndex(idx >= 0 ? idx : 0);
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
