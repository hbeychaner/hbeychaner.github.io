/* Client-side search, year, tag, map-location, and collapsible expander logic */
(function () {
    "use strict";

    const searchInput = document.getElementById("blog-search");
    const yearSelect = document.getElementById("blog-year");
    const tagSelect = document.getElementById("blog-tag");
    const statusEl = document.getElementById("filter-status");
    const bannerEl = document.getElementById("map-filter-banner");
    const bannerLabel = document.getElementById("map-filter-label");
    const clearBtn = document.getElementById("clear-map-filter");
    const toggleAllBtn = document.getElementById("toggle-all-groups");
    const modeButtons = Array.from(document.querySelectorAll("[data-group-mode]"));
    const regionView = document.getElementById("archive-by-region");
    const yearView = document.getElementById("archive-by-year");

    if (!searchInput || !yearSelect || !tagSelect || !statusEl || !regionView || !yearView) {
        return;
    }

    let activeLocation = "";
    let activeMode = "region";

    function getActiveContainer() {
        return activeMode === "year" ? yearView : regionView;
    }

    function cardMatches(card, query, year, tag) {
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
        return matchesQuery && matchesYear && matchesTag && matchesLocation;
    }

    function updateGroupCountsAndVisibility(container, hasActiveFilter) {
        const query = searchInput.value.trim().toLowerCase();
        const year = yearSelect.value;
        const tag = tagSelect.value;
        let totalVisible = 0;
        let totalCards = 0;

        if (container === regionView) {
            for (const continentEl of container.querySelectorAll("[data-continent-group]")) {
                let continentVisible = 0;
                for (const countryEl of continentEl.querySelectorAll("[data-country-group]")) {
                    let countryVisible = 0;
                    for (const card of countryEl.querySelectorAll("[data-post-card]")) {
                        totalCards += 1;
                        const show = cardMatches(card, query, year, tag);
                        card.hidden = !show;
                        if (show) {
                            countryVisible += 1;
                        }
                    }
                    countryEl.hidden = countryVisible === 0;
                    const countEl = countryEl.querySelector(":scope > summary [data-group-count]");
                    if (countEl) {
                        countEl.textContent = String(countryVisible);
                    }
                    if (hasActiveFilter && countryVisible > 0) {
                        countryEl.open = true;
                    }
                    continentVisible += countryVisible;
                }
                continentEl.hidden = continentVisible === 0;
                const cCountEl = continentEl.querySelector(":scope > summary [data-group-count]");
                if (cCountEl) {
                    cCountEl.textContent = String(continentVisible);
                }
                if (hasActiveFilter && continentVisible > 0) {
                    continentEl.open = true;
                }
                totalVisible += continentVisible;
            }
        } else {
            for (const yearEl of container.querySelectorAll("[data-year-group]")) {
                let yearVisible = 0;
                for (const card of yearEl.querySelectorAll("[data-post-card]")) {
                    totalCards += 1;
                    const show = cardMatches(card, query, year, tag);
                    card.hidden = !show;
                    if (show) {
                        yearVisible += 1;
                    }
                }
                yearEl.hidden = yearVisible === 0;
                const yCountEl = yearEl.querySelector(":scope > summary [data-group-count]");
                if (yCountEl) {
                    yCountEl.textContent = String(yearVisible);
                }
                if (hasActiveFilter && yearVisible > 0) {
                    yearEl.open = true;
                }
                totalVisible += yearVisible;
            }
        }

        return { totalVisible, totalCards };
    }

    function syncToggleAllLabel() {
        if (!toggleAllBtn) {
            return;
        }
        const visibleGroups = Array.from(
            getActiveContainer().querySelectorAll("details.archive-group")
        ).filter((d) => !d.hidden);
        const allOpen = visibleGroups.length > 0 && visibleGroups.every((d) => d.open);
        toggleAllBtn.textContent = allOpen ? "Collapse all" : "Expand all";
    }

    function applyFilters() {
        const hasActiveFilter = Boolean(
            searchInput.value.trim() || yearSelect.value || tagSelect.value || activeLocation
        );
        const { totalVisible, totalCards } = updateGroupCountsAndVisibility(
            getActiveContainer(),
            hasActiveFilter
        );

        if (bannerEl && bannerLabel) {
            if (activeLocation) {
                bannerEl.hidden = false;
                bannerLabel.textContent = `Filtered to location: ${activeLocation} (${totalVisible} post${totalVisible === 1 ? "" : "s"})`;
            } else {
                bannerEl.hidden = true;
            }
        }

        const locSuffix = activeLocation ? ` in ${activeLocation}` : "";
        statusEl.textContent = `Showing ${totalVisible} of ${totalCards} posts${locSuffix}`;
        syncToggleAllLabel();
    }

    function setGroupMode(mode) {
        activeMode = mode === "year" ? "year" : "region";
        regionView.hidden = activeMode !== "region";
        yearView.hidden = activeMode !== "year";
        for (const btn of modeButtons) {
            const isActive = btn.dataset.groupMode === activeMode;
            btn.classList.toggle("primary", isActive);
            btn.setAttribute("aria-pressed", String(isActive));
        }
        applyFilters();
    }

    function setLocationFilter(locationLabel) {
        activeLocation = locationLabel || "";
        applyFilters();
    }

    window.TravelAcornFilter = {
        setLocation: setLocationFilter,
    };

    for (const btn of modeButtons) {
        btn.addEventListener("click", function () {
            setGroupMode(btn.dataset.groupMode || "region");
        });
    }

    if (toggleAllBtn) {
        toggleAllBtn.addEventListener("click", function () {
            const groups = Array.from(
                getActiveContainer().querySelectorAll("details.archive-group")
            ).filter((d) => !d.hidden);
            const shouldOpen = !groups.every((d) => d.open);
            for (const g of groups) {
                g.open = shouldOpen;
            }
            syncToggleAllLabel();
        });
    }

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
    setGroupMode(params.get("group") === "year" ? "year" : "region");
})();
