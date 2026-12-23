// Hub map: plots every location from window.LOCATIONS on a Leaflet/OpenStreetMap
// map and labels each marker with the current water temperature read from
// /latest_temps.json (generated every 2h by get_daily_temp.py).
//
// Leaflet (window.L), locations.js (window.LOCATIONS) and i18n.js (t) are all
// loaded before this script. Keyless — no API key, no billing.

(function () {
    // Map a temperature to a cold→warm colour across the Black Sea's ~4–28 °C range.
    function tempColor(temp) {
        if (temp == null || isNaN(temp)) return '#888';
        // Twin of TEMP_STOPS in data.js (which the hub doesn't load).
        const stops = [[4, [30, 79, 163]], [9, [58, 130, 208]], [13, [118, 178, 228]],
            [17, [190, 208, 214]], [20, [245, 203, 152]], [24, [240, 136, 92]], [28, [208, 63, 48]]];
        temp = Math.max(4, Math.min(28, temp));
        const i = Math.max(1, stops.findIndex(s => temp <= s[0]));
        const [t0, c0] = stops[i - 1], [t1, c1] = stops[i];
        return 'rgb(' + c0.map((c, j) =>
            Math.round(c + (c1[j] - c) * (temp - t0) / (t1 - t0))).join(',') + ')';
    }

    // Cluster bubble: average of the member temperatures, with a member count.
    function clusterIcon(cluster) {
        const temps = cluster.getAllChildMarkers()
            .map(m => m.options.temp)
            .filter(v => v != null);
        const avg = temps.length ? temps.reduce((a, b) => a + b, 0) / temps.length : null;
        const label = avg != null ? avg.toFixed(1) + '°' : '–';
        return L.divIcon({
            className: 'map-temp-pin',
            html: '<span class="map-temp-pin-inner map-cluster" style="--wh-color:'
                + tempColor(avg) + '">' + label
                + '<span class="map-cluster-count">' + cluster.getChildCount() + '</span></span>',
            iconSize: null
        });
    }

    // markercluster puts a bubble at the average position of its members, which
    // on a curved coast is often out at sea. Show it at the member nearest to
    // that average instead (_wLatLng keeps the average for parent clusters).
    function snapClustersToMembers() {
        const proto = L.MarkerCluster.prototype;
        const recalculate = proto._recalculateBounds;
        proto._recalculateBounds = function () {
            recalculate.call(this);
            const centre = this._wLatLng;
            if (!centre) return;
            let best = Infinity;
            this.getAllChildMarkers().forEach(m => {
                const d = centre.distanceTo(m.getLatLng());
                if (d < best) { best = d; this._latlng = m.getLatLng(); }
            });
        };
    }

    let map = null;

    function initMap() {
        const el = document.getElementById('map');
        if (!el || !window.L || !window.LOCATIONS) return;

        // Fit the view to the locations straight away (their coordinates are in
        // locations.js), rather than loading a fixed view first and jumping.
        // zoomSnap 0.25 lets the fit land between whole zoom levels instead of
        // rounding down to one that shows half of Europe around the sea; the
        // +/- buttons still step a whole level. The side padding keeps the
        // edge pins' temperature labels inside the frame.
        const coords = Object.values(window.LOCATIONS)
            .filter(loc => typeof loc.lat === 'number' && typeof loc.lon === 'number')
            .map(loc => [loc.lat, loc.lon]);
        map = L.map('map', { scrollWheelZoom: false, zoomSnap: 0.25, zoomDelta: 1 });
        // Re-measure first: the layout can still shift after the map is created.
        const fitToLocations = () => {
            map.invalidateSize();
            if (coords.length) map.fitBounds(coords, { padding: [36, 24] });
            else map.setView([43.4, 34.0], 6);
        };
        fitToLocations();
        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
            maxZoom: 18,
            attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        }).addTo(map);

        // Group nearby pins into one bubble (average temperature + count) so the
        // 50+ locations don't pile up at basin zoom; they split apart on zoom-in.
        if (L.MarkerCluster) snapClustersToMembers();
        const group = window.L.markerClusterGroup
            ? L.markerClusterGroup({
                maxClusterRadius: 64,
                showCoverageOnHover: false,
                spiderfyOnMaxZoom: true,
                disableClusteringAtZoom: 11,
                iconCreateFunction: clusterIcon
            })
            : L.layerGroup();
        map.addLayer(group);

        fetch('/latest_temps.json')
            .then(r => (r.ok ? r.json() : {}))
            .catch(() => ({}))
            .then(latest => {
                Object.keys(window.LOCATIONS).forEach(id => {
                    const loc = window.LOCATIONS[id];
                    if (typeof loc.lat !== 'number' || typeof loc.lon !== 'number') return;

                    const rec = latest[id];
                    const temp = rec ? rec.temp : null;
                    const name = t(loc.nameKey).split(',')[0];
                    const hasTemp = temp != null && !isNaN(temp);
                    const pinText = hasTemp ? temp.toFixed(1) + '°' : '–';
                    const popupTemp = hasTemp ? temp.toFixed(1) + ' °C' : '–';

                    const icon = L.divIcon({
                        className: 'map-temp-pin',
                        html: '<span class="map-temp-pin-inner" style="--wh-color:'
                            + tempColor(temp) + '">' + pinText + '</span>',
                        iconSize: null,
                        popupAnchor: [0, -32]
                    });

                    const dateLine = rec
                        ? '<div class="map-popup-date">' + rec.date + '</div>' : '';
                    L.marker([loc.lat, loc.lon], { icon, title: name, temp: hasTemp ? temp : null })
                        .addTo(group)
                        .bindPopup(
                            '<div class="map-popup">'
                            + '<div class="map-popup-name">' + loc.flag + ' ' + name + '</div>'
                            + '<div class="map-popup-temp">' + popupTemp + '</div>'
                            + dateLine
                            + '<a class="map-popup-link" href="' + (window.LANG_PREFIX || '') + '/' + id + '/">'
                            + t('map_view') + '</a>'
                            + '</div>'
                        );

                });

                // Label each home-screen location card with the same current
                // temperature, colour-matched to the map pins.
                document.querySelectorAll('.hub-card[data-loc]').forEach(card => {
                    const span = card.querySelector('.hub-temp');
                    const rec = latest[card.dataset.loc];
                    if (!span) return;
                    const temp = rec ? rec.temp : null;
                    if (temp != null && !isNaN(temp)) {
                        span.textContent = temp.toFixed(1) + '°';
                        span.style.setProperty('--wh-color', tempColor(temp));
                    }
                });

                fitToLocations();
                renderSummary(latest);
                initHubTools(latest);
            });
    }

    // "Warmest now / Coldest now" chips above the map.
    function renderSummary(latest) {
        const el = document.getElementById('hub-summary');
        if (!el) return;
        const rows = Object.keys(window.LOCATIONS)
            .filter(id => latest[id] && latest[id].temp != null && !isNaN(latest[id].temp))
            .map(id => ({ id, temp: latest[id].temp }))
            .sort((a, b) => b.temp - a.temp);
        if (rows.length < 2) return;
        const chip = (row, key) => {
            const loc = window.LOCATIONS[row.id];
            return '<a class="hub-chip" href="' + (window.LANG_PREFIX || '') + '/' + row.id + '/">'
                + '<span class="hub-chip-label">' + t(key) + '</span> '
                + t(loc.nameKey).split(',')[0]
                + ' <b style="--wh-color:' + tempColor(row.temp) + '">' + row.temp.toFixed(1) + '°</b></a>';
        };
        el.innerHTML = chip(rows[0], 'hub_warmest') + chip(rows[rows.length - 1], 'hub_coldest');
    }

    // Search box + "sort by temperature" toggle for the location cards.
    function initHubTools(latest) {
        const search = document.getElementById('hub-search');
        const sort = document.getElementById('hub-sort');
        const wrap = document.getElementById('hub-locations');
        const empty = document.getElementById('hub-no-match');
        if (!search || !sort || !wrap) return;
        const cards = Array.from(wrap.querySelectorAll('.hub-card[data-loc]'));
        // Remember each card's home so un-sorting restores the country groups.
        const homes = cards.map(c => ({ card: c, parent: c.parentNode }));
        const flat = document.createElement('div');
        flat.className = 'hub-grid hub-flat';
        flat.hidden = true;
        wrap.appendChild(flat);
        const tempOf = c => {
            const rec = latest[c.dataset.loc];
            return rec && rec.temp != null && !isNaN(rec.temp) ? rec.temp : -Infinity;
        };

        let wasSearching = false;
        function apply() {
            const q = search.value.trim().toLowerCase();
            // The search box sits above the map: hide the map while searching
            // so the matches show up right under the box.
            const searching = !!q;
            if (document.body.classList.toggle('hub-searching', searching) !== wasSearching) {
                wasSearching = searching;
                if (!searching && map) map.invalidateSize();
            }
            if (sort.checked) {
                cards.slice().sort((a, b) => tempOf(b) - tempOf(a)).forEach(c => flat.appendChild(c));
            } else {
                homes.forEach(h => h.parent.appendChild(h.card));
            }
            flat.hidden = !sort.checked;
            let shown = 0;
            cards.forEach(c => {
                const match = !q || c.dataset.search.indexOf(q) !== -1;
                c.hidden = !match;
                if (match) shown++;
            });
            wrap.querySelectorAll('.hub-section').forEach(sec => {
                sec.hidden = sort.checked || !sec.querySelector('.hub-card:not([hidden])');
            });
            if (empty) empty.hidden = shown > 0;
        }
        search.addEventListener('input', apply);
        sort.addEventListener('change', apply);
    }

    document.addEventListener('DOMContentLoaded', initMap);
})();
