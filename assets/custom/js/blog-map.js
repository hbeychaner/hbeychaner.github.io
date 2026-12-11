/* Interactive dark-themed Leaflet world map for Travel Acorn blog dispatches */
(function () {
    "use strict";

    const mapEl = document.getElementById("travel-map");
    if (!mapEl || typeof window.L === "undefined") {
        return;
    }

    const L = window.L;
    const map = L.map(mapEl, {
        center: [28, 12],
        zoom: 2,
        minZoom: 2,
        maxZoom: 12,
        scrollWheelZoom: false,
        worldCopyJump: true,
    });

    L.tileLayer("https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png", {
        attribution:
            '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> &copy; <a href="https://carto.com/attributions">CARTO</a>',
        subdomains: "abcd",
        maxZoom: 18,
    }).addTo(map);

    function escapeHtml(value) {
        const div = document.createElement("div");
        div.textContent = value || "";
        return div.innerHTML;
    }

    function buildPopupHtml(pin) {
        const count = pin.posts.length;
        const header = `<div class="map-popup-header"><strong>${escapeHtml(pin.label)}</strong><span>${count} post${count === 1 ? "" : "s"}</span></div>`;
        const items = pin.posts
            .slice(0, 8)
            .map(
                (p) =>
                    `<li><a href="${escapeHtml(p.url)}">${escapeHtml(p.title)}</a> <span class="map-popup-date">${escapeHtml(p.date)}</span></li>`
            )
            .join("");
        const moreNote =
            count > 8 ? `<div class="map-popup-more">+ ${count - 8} more posts</div>` : "";
        const filterBtn = `<button type="button" class="button small map-popup-filter" data-filter-loc="${escapeHtml(pin.label)}">Filter archive to ${escapeHtml(pin.label)}</button>`;
        return `<div class="map-popup">${header}<ul class="map-popup-list">${items}</ul>${moreNote}${filterBtn}</div>`;
    }

    fetch("/blog/map-data.json")
        .then((res) => (res.ok ? res.json() : []))
        .then((pins) => {
            if (!Array.isArray(pins) || pins.length === 0) {
                return;
            }
            const bounds = [];
            for (const pin of pins) {
                const radius = Math.min(16, 6 + Math.sqrt(pin.posts.length) * 2.4);
                const marker = L.circleMarker([pin.lat, pin.lng], {
                    radius,
                    color: "#ffffff",
                    weight: 1.5,
                    fillColor: "#6ec1e4",
                    fillOpacity: 0.78,
                }).addTo(map);

                marker.bindTooltip(`${pin.label} (${pin.posts.length})`, {
                    direction: "top",
                    offset: [0, -6],
                });
                marker.bindPopup(buildPopupHtml(pin), { maxWidth: 300 });
                marker.on("popupopen", function (ev) {
                    const popupEl = ev.popup.getElement();
                    if (!popupEl) {
                        return;
                    }
                    const btn = popupEl.querySelector("[data-filter-loc]");
                    if (btn && window.TravelAcornFilter) {
                        btn.addEventListener("click", function () {
                            window.TravelAcornFilter.setLocation(pin.label);
                            const status = document.getElementById("filter-status");
                            if (status) {
                                status.scrollIntoView({ behavior: "smooth", block: "nearest" });
                            }
                        });
                    }
                });
                bounds.push([pin.lat, pin.lng]);
            }
            if (bounds.length > 0) {
                map.fitBounds(bounds, { padding: [24, 24], maxZoom: 4 });
            }
        })
        .catch(() => {
            // Map data is progressive enhancement; archive filters remain usable.
        });
})();
