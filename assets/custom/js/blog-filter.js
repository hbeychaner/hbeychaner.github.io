/* Lightweight client-side search & year/tag filtering for the Travel Acorn blog archive */
(function () {
    "use strict";

    const searchInput = document.getElementById("blog-search");
    const yearSelect = document.getElementById("blog-year");
    const tagSelect = document.getElementById("blog-tag");
    const statusEl = document.getElementById("filter-status");
    const cards = Array.from(document.querySelectorAll("[data-post-card]"));

    if (!searchInput || !yearSelect || !tagSelect || !statusEl || cards.length === 0) {
        return;
    }

    function applyFilters() {
        const query = searchInput.value.trim().toLowerCase();
        const year = yearSelect.value;
        const tag = tagSelect.value;
        let visible = 0;

        for (const card of cards) {
            const title = (card.dataset.title || "").toLowerCase();
            const excerpt = (card.dataset.excerpt || "").toLowerCase();
            const cardYear = card.dataset.year || "";
            const cardTags = (card.dataset.tags || "").split(",").filter(Boolean);

            const matchesQuery =
                !query ||
                title.includes(query) ||
                excerpt.includes(query) ||
                cardTags.some((t) => t.includes(query));
            const matchesYear = !year || cardYear === year;
            const matchesTag = !tag || cardTags.includes(tag);

            const show = matchesQuery && matchesYear && matchesTag;
            card.hidden = !show;
            if (show) {
                visible += 1;
            }
        }

        statusEl.textContent = `Showing ${visible} of ${cards.length} posts`;
    }

    searchInput.addEventListener("input", applyFilters);
    yearSelect.addEventListener("change", applyFilters);
    tagSelect.addEventListener("change", applyFilters);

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
    applyFilters();
})();
