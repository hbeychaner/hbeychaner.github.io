/* Interactive dark-themed Leaflet world map with post-count clustering */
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

    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution:
            '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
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

    function makePinIcon(count) {
        const size = Math.min(38, 22 + Math.round(Math.sqrt(count) * 4));
        return L.divIcon({
            html: `<span class="travel-pin-badge">${count}</span>`,
            className: "travel-pin-icon",
            iconSize: [size, size],
            iconAnchor: [size / 2, size / 2],
        });
    }

    const clusterLayer =
        typeof L.markerClusterGroup === "function"
            ? L.markerClusterGroup({
                  maxClusterRadius: 42,
                  showCoverageOnHover: false,
                  iconCreateFunction: function (cluster) {
                      const totalPosts = cluster
                          .getAllChildMarkers()
                          .reduce((sum, m) => sum + (m.options.postCount || 1), 0);
                      const size = Math.min(46, 28 + Math.round(Math.sqrt(totalPosts) * 3.5));
                      return L.divIcon({
                          html: `<span class="travel-pin-badge travel-pin-cluster">${totalPosts}</span>`,
                          className: "travel-pin-icon",
                          iconSize: [size, size],
                          iconAnchor: [size / 2, size / 2],
                      });
                  },
              })
            : null;

    if (clusterLayer) {
        map.addLayer(clusterLayer);
    }

    fetch("/blog/map-data.json")
        .then((res) => (res.ok ? res.json() : []))
        .then((pins) => {
            if (!Array.isArray(pins) || pins.length === 0) {
                return;
            }
            const bounds = [];
            for (const pin of pins) {
                const count = pin.posts.length;
                const marker = L.marker([pin.lat, pin.lng], {
                    icon: makePinIcon(count),
                    postCount: count,
                });

                marker.bindTooltip(`${pin.label} (${count})`, {
                    direction: "top",
                    offset: [0, -10],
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

                if (clusterLayer) {
                    clusterLayer.addLayer(marker);
                } else {
                    marker.addTo(map);
                }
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
