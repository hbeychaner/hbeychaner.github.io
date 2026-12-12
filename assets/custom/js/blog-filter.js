/* Compact region/year chip browser + search/country/year/map-location filtering */
(function () {
    "use strict";

    const searchInput = document.getElementById("blog-search");
    const countrySelect = document.getElementById("blog-country");
    const yearSelect = document.getElementById("blog-year");
    const statusEl = document.getElementById("filter-status");
    const bannerEl = document.getElementById("map-filter-banner");
    const bannerLabel = document.getElementById("map-filter-label");
    const clearBtn = document.getElementById("clear-map-filter");
    const resultsAnchor = document.getElementById("archive-results");
    const resultsGrid = document.getElementById("filtered-post-grid");
    const modeButtons = Array.from(document.querySelectorAll("[data-group-mode]"));
    const regionView = document.getElementById("archive-by-region");
    const yearView = document.getElementById("archive-by-year");
    const countryChips = Array.from(document.querySelectorAll("[data-country-chip]"));
    const yearChips = Array.from(document.querySelectorAll("[data-year-chip]"));
    const cards = Array.from(document.querySelectorAll("[data-post-card]"));

    if (!searchInput || !countrySelect || !yearSelect || !statusEl || !resultsGrid) {
        return;
    }

    let activeLocation = "";
    let activeTag = "";
    let activeMode = "region";

    function scrollToResults() {
        if (!resultsAnchor) {
            return;
        }
        resultsAnchor.scrollIntoView({ behavior: "smooth", block: "start" });
    }

    function applyFilters() {
        const query = searchInput.value.trim().toLowerCase();
        const country = countrySelect.value;
        const year = yearSelect.value;
        const hasFilter = Boolean(query || country || year || activeLocation || activeTag);

        countryChips.forEach((chip) => {
            chip.classList.toggle("is-active", chip.dataset.countryChip === country && !activeLocation);
        });
        yearChips.forEach((chip) => {
            chip.classList.toggle("is-active", chip.dataset.yearChip === year && !activeLocation);
        });

        if (!hasFilter) {
            resultsGrid.hidden = true;
            if (bannerEl) {
                bannerEl.hidden = true;
            }
            statusEl.textContent = `Select a region, country, or filter to browse ${cards.length} posts`;
            return;
        }

        let visible = 0;
        for (const card of cards) {
            const title = (card.dataset.title || "").toLowerCase();
            const excerpt = (card.dataset.excerpt || "").toLowerCase();
            const cardYear = card.dataset.year || "";
            const cardLocation = card.dataset.location || "";
            const cardCountry = card.dataset.country || "";
            const cardTags = (card.dataset.tags || "").split(",").filter(Boolean);

            const matchesQuery =
                !query ||
                title.includes(query) ||
                excerpt.includes(query) ||
                cardLocation.toLowerCase().includes(query) ||
                cardCountry.toLowerCase().includes(query) ||
                cardTags.some((t) => t.includes(query));
            const matchesCountry = !country || cardCountry === country;
            const matchesYear = !year || cardYear === year;
            const matchesLocation = !activeLocation || cardLocation === activeLocation;
            const matchesTag = !activeTag || cardTags.includes(activeTag);

            const show =
                matchesQuery && matchesCountry && matchesYear && matchesLocation && matchesTag;
            card.hidden = !show;
            if (show) {
                visible += 1;
            }
        }

        resultsGrid.hidden = false;

        const parts = [];
        if (activeLocation) parts.push(activeLocation);
        if (country) parts.push(country);
        if (year) parts.push(year);
        if (activeTag) parts.push(`#${activeTag}`);
        if (query) parts.push(`"${searchInput.value.trim()}"`);

        if (bannerEl && bannerLabel) {
            bannerEl.hidden = false;
            bannerLabel.textContent = `Showing ${visible} post${visible === 1 ? "" : "s"} for ${parts.join(" · ")}`;
        }
        statusEl.textContent = `Showing ${visible} of ${cards.length} posts`;
    }

    function clearAllFilters() {
        searchInput.value = "";
        countrySelect.value = "";
        yearSelect.value = "";
        activeLocation = "";
        activeTag = "";
        applyFilters();
    }

    function setGroupMode(mode) {
        activeMode = mode === "year" ? "year" : "region";
        if (regionView) regionView.hidden = activeMode !== "region";
        if (yearView) yearView.hidden = activeMode !== "year";
        for (const btn of modeButtons) {
            const isActive = btn.dataset.groupMode === activeMode;
            btn.classList.toggle("primary", isActive);
            btn.setAttribute("aria-pressed", String(isActive));
        }
    }

    function setLocationFilter(locationLabel) {
        searchInput.value = "";
        countrySelect.value = "";
        yearSelect.value = "";
        activeTag = "";
        activeLocation = locationLabel || "";
        applyFilters();
        if (activeLocation) {
            scrollToResults();
        }
    }

    window.TravelAcornFilter = {
        setLocation: setLocationFilter,
    };

    for (const btn of modeButtons) {
        btn.addEventListener("click", () => setGroupMode(btn.dataset.groupMode || "region"));
    }

    for (const chip of countryChips) {
        chip.addEventListener("click", () => {
            const picked = chip.dataset.countryChip || "";
            activeLocation = "";
            activeTag = "";
            countrySelect.value = countrySelect.value === picked ? "" : picked;
            applyFilters();
            if (countrySelect.value) {
                scrollToResults();
            }
        });
    }

    for (const chip of yearChips) {
        chip.addEventListener("click", () => {
            const picked = chip.dataset.yearChip || "";
            activeLocation = "";
            activeTag = "";
            yearSelect.value = yearSelect.value === picked ? "" : picked;
            applyFilters();
            if (yearSelect.value) {
                scrollToResults();
            }
        });
    }

    searchInput.addEventListener("input", () => {
        activeLocation = "";
        applyFilters();
    });
    countrySelect.addEventListener("change", () => {
        activeLocation = "";
        applyFilters();
    });
    yearSelect.addEventListener("change", () => {
        activeLocation = "";
        applyFilters();
    });
    if (clearBtn) {
        clearBtn.addEventListener("click", clearAllFilters);
    }

    const params = new URLSearchParams(window.location.search);
    if (params.has("tag")) activeTag = params.get("tag") || "";
    if (params.has("country")) countrySelect.value = params.get("country") || "";
    if (params.has("year")) yearSelect.value = params.get("year") || "";
    if (params.has("q")) searchInput.value = params.get("q") || "";
    if (params.has("location")) activeLocation = params.get("location") || "";
    setGroupMode(params.get("group") === "year" ? "year" : "region");
    applyFilters();
})();
