/* Inline full-stage scroll-snap photography carousels with thumbnail strip navigation */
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
        const thumbs = Array.from(carousel.querySelectorAll("[data-thumb-index]"));
        const slides = Array.from(carousel.querySelectorAll(".carousel-slide"));

        if (!track || slides.length === 0) {
            return;
        }

        let currentIdx = 0;
        let lastAnnounced = 0;
        let rafPending = false;
        let settleTimer = null;

        function findNearestIndex() {
            const slideWidth = track.clientWidth;
            if (slideWidth <= 0) {
                return 0;
            }
            return Math.max(0, Math.min(slides.length - 1, Math.round(track.scrollLeft / slideWidth)));
        }

        function setActiveUi(idx, announce) {
            currentIdx = idx;
            if (counterEl) {
                counterEl.textContent = `${idx + 1} / ${slides.length}`;
            }
            for (let i = 0; i < thumbs.length; i += 1) {
                const isActive = i === idx;
                thumbs[i].setAttribute("aria-current", isActive ? "true" : "false");
                if (isActive) {
                    thumbs[i].scrollIntoView({
                        behavior: prefersReducedMotion() ? "auto" : "smooth",
                        block: "nearest",
                        inline: "center",
                    });
                }
            }
            if (announce && statusEl && idx !== lastAnnounced) {
                lastAnnounced = idx;
                statusEl.textContent = `Photo ${idx + 1} of ${slides.length}`;
            }
        }

        function goTo(targetIdx) {
            const wrapped = ((targetIdx % slides.length) + slides.length) % slides.length;
            const slideWidth = track.clientWidth;
            track.scrollTo({
                left: wrapped * slideWidth,
                behavior: prefersReducedMotion() ? "auto" : "smooth",
            });
            setActiveUi(wrapped, false);
        }

        if (prevBtn) {
            prevBtn.addEventListener("click", () => goTo(currentIdx - 1));
        }
        if (nextBtn) {
            nextBtn.addEventListener("click", () => goTo(currentIdx + 1));
        }

        thumbs.forEach((btn, idx) => {
            btn.addEventListener("click", () => goTo(idx));
        });

        track.addEventListener("keydown", (ev) => {
            if (ev.key === "ArrowLeft") {
                ev.preventDefault();
                goTo(currentIdx - 1);
            } else if (ev.key === "ArrowRight") {
                ev.preventDefault();
                goTo(currentIdx + 1);
            }
        });

        const hasScrollEnd = "onscrollend" in window;
        track.addEventListener(
            "scroll",
            () => {
                if (!rafPending) {
                    rafPending = true;
                    window.requestAnimationFrame(() => {
                        rafPending = false;
                        const idx = findNearestIndex();
                        if (idx !== currentIdx) {
                            setActiveUi(idx, false);
                        }
                    });
                }
                if (!hasScrollEnd) {
                    window.clearTimeout(settleTimer);
                    settleTimer = window.setTimeout(() => setActiveUi(findNearestIndex(), true), 150);
                }
            },
            { passive: true }
        );

        if (hasScrollEnd) {
            track.addEventListener("scrollend", () => setActiveUi(findNearestIndex(), true));
        }

        setActiveUi(0, false);
    }

    for (const carousel of document.querySelectorAll("[data-carousel]")) {
        initCarousel(carousel);
    }
})();
