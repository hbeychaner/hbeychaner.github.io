/* Client-side search, year, tag, and map-location filtering for the Travel Acorn archive */
(function () {
    "use strict";

    const searchInput = document.getElementById("blog-search");
    const yearSelect = document.getElementById("blog-year");
    const tagSelect = document.getElementById("blog-tag");
    const statusEl = document.getElementById("filter-status");
    const bannerEl = document.getElementById("map-filter-banner");
    const bannerLabel = document.getElementById("map-filter-label");
    const clearBtn = document.getElementById("clear-map-filter");
    const cards = Array.from(document.querySelectorAll("[data-post-card]"));

    if (!searchInput || !yearSelect || !tagSelect || !statusEl || cards.length === 0) {
        return;
    }

    let activeLocation = "";

    function applyFilters() {
        const query = searchInput.value.trim().toLowerCase();
        const year = yearSelect.value;
        const tag = tagSelect.value;
        let visible = 0;

        for (const card of cards) {
            const title = (card.dataset.title || "").toLowerCase();
            const excerpt = (card.dataset.excerpt || "").toLowerCase();
            const cardYear = card.dataset.year || "";
            const cardLocation = card.dataset.location || "";
            const cardCountry = (card.dataset.country || "").toLowerCase();
            const cardTags = (card.dataset.tags || "").split(",").filter(Boolean);

            const matchesQuery =
                !query ||
                title.includes(query) ||
                excerpt.includes(query) ||
                cardLocation.toLowerCase().includes(query) ||
                cardCountry.includes(query) ||
                cardTags.some((t) => t.includes(query));
            const matchesYear = !year || cardYear === year;
            const matchesTag = !tag || cardTags.includes(tag);
            const matchesLocation = !activeLocation || cardLocation === activeLocation;

            const show = matchesQuery && matchesYear && matchesTag && matchesLocation;
            card.hidden = !show;
            if (show) {
                visible += 1;
            }
        }

        if (bannerEl && bannerLabel) {
            if (activeLocation) {
                bannerEl.hidden = false;
                bannerLabel.textContent = `Filtered to location: ${activeLocation} (${visible} post${visible === 1 ? "" : "s"})`;
            } else {
                bannerEl.hidden = true;
            }
        }

        const locSuffix = activeLocation ? ` in ${activeLocation}` : "";
        statusEl.textContent = `Showing ${visible} of ${cards.length} posts${locSuffix}`;
    }

    function setLocationFilter(locationLabel) {
        activeLocation = locationLabel || "";
        applyFilters();
    }

    window.TravelAcornFilter = {
        setLocation: setLocationFilter,
    };

    searchInput.addEventListener("input", applyFilters);
    yearSelect.addEventListener("change", applyFilters);
    tagSelect.addEventListener("change", applyFilters);
    if (clearBtn) {
        clearBtn.addEventListener("click", function () {
            setLocationFilter("");
        });
    }

    const params = new URLSearchParams(window.location.search);
    if (params.has("tag")) {
        tagSelect.value = params.get("tag") || "";
    }
    if (params.has("year")) {
        yearSelect.value = params.get("year") || "";
    }
    if (params.has("q")) {
        searchInput.value = params.get("q") || "";
    }
    if (params.has("location")) {
        activeLocation = params.get("location") || "";
    }
    applyFilters();
})();
