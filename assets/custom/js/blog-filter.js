/* Blog archive horizontal post carousels + search/country/year/map-location filtering */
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
    const cards = Array.from(document.querySelectorAll("[data-post-card]"));

    if (!searchInput || !countrySelect || !yearSelect || !statusEl || !resultsGrid) {
        return;
    }

    let activeLocation = "";
    let activeTag = "";
    let activeMode = "region";

    // Wire horizontal post carousels inside each Continent and Year expander
    for (const viewport of document.querySelectorAll("[data-post-carousel]")) {
        const track = viewport.querySelector("[data-pc-track]");
        const prevBtn = viewport.querySelector("[data-pc-prev]");
        const nextBtn = viewport.querySelector("[data-pc-next]");
        if (!track) {
            continue;
        }
        const scrollStep = () => Math.max(280, Math.round(track.clientWidth * 0.8));
        if (prevBtn) {
            prevBtn.addEventListener("click", () => {
                track.scrollBy({ left: -scrollStep(), behavior: "smooth" });
            });
        }
        if (nextBtn) {
            nextBtn.addEventListener("click", () => {
                track.scrollBy({ left: scrollStep(), behavior: "smooth" });
            });
        }
    }

    // Wire inline country filter pills inside each Continent expander
    for (const continentEl of document.querySelectorAll("[data-continent-group]")) {
        const chips = Array.from(continentEl.querySelectorAll("[data-country-chip]"));
        const slideCards = Array.from(continentEl.querySelectorAll("[data-carousel-country]"));
        const track = continentEl.querySelector("[data-pc-track]");
        chips.forEach((chip) => {
            chip.addEventListener("click", () => {
                const picked = chip.dataset.countryChip || "";
                chips.forEach((c) => c.classList.toggle("is-active", c === chip));
                for (const card of slideCards) {
                    card.hidden = Boolean(picked) && card.dataset.carouselCountry !== picked;
                }
                if (track) {
                    track.scrollTo({ left: 0, behavior: "smooth" });
                }
            });
        });
    }

    function scrollToResults() {
        if (!resultsAnchor) {
            return;
        }
        resultsAnchor.scrollIntoView({ behavior: "smooth", block: "start" });
    }

    function updateBrowserVisibility(hasFilter) {
        if (regionView) {
            regionView.hidden = hasFilter || activeMode !== "region";
        }
        if (yearView) {
            yearView.hidden = hasFilter || activeMode !== "year";
        }
        resultsGrid.hidden = !hasFilter;
    }

    function applyFilters() {
        const query = searchInput.value.trim().toLowerCase();
        const country = countrySelect.value;
        const year = yearSelect.value;
        const hasFilter = Boolean(query || country || year || activeLocation || activeTag);

        updateBrowserVisibility(hasFilter);

        if (!hasFilter) {
            if (bannerEl) {
                bannerEl.hidden = true;
            }
            statusEl.textContent = `${cards.length} posts available — browse by region or year below`;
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
        for (const btn of modeButtons) {
            const isActive = btn.dataset.groupMode === activeMode;
            btn.classList.toggle("primary", isActive);
            btn.setAttribute("aria-pressed", String(isActive));
        }
        applyFilters();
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
})();
