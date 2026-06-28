/* Каталог: переключатель список/карта, «Показать ещё», пины Яндекс.Карт. */
(function () {
  "use strict";
  var cfg = window.PLAYBASE || { hasYandex: false, query: "" };

  var listView = document.getElementById("list-view");
  var mapView = document.getElementById("map-view");
  var btnList = document.getElementById("view-list");
  var btnMap = document.getElementById("view-map");
  var cards = document.getElementById("cards");
  var loadMore = document.getElementById("load-more");
  var countEl = document.getElementById("results-count");

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  function priceText(c) {
    if (c.price_from == null && c.price_to == null) return "";
    if (c.price_from != null && c.price_to != null)
      return c.price_from === c.price_to ? c.price_from + " ₽/час" : c.price_from + "–" + c.price_to + " ₽/час";
    if (c.price_from != null) return "от " + c.price_from + " ₽/час";
    return "до " + c.price_to + " ₽/час";
  }

  var SPORT_EMOJI = { tennis: "🎾", padel: "🏓", both: "🎾🏓" };

  function buildCard(c) {
    var p = priceText(c);
    var coords = (c.lat != null && c.lon != null) ? ' data-lat="' + c.lat + '" data-lon="' + c.lon + '"' : "";
    var html = '<article class="court-card group rounded-2xl border border-gray-100 overflow-hidden hover:shadow-lg transition flex flex-col" data-id="' + c.id + '"' + coords + ">";
    html += '<a href="' + esc(c.url) + '" class="block h-32 relative bg-ink text-white">';
    html += '<div class="absolute inset-0 opacity-30" style="background-image:radial-gradient(circle at 30% 30%, #16A34A 0, transparent 55%);"></div>';
    html += '<div class="absolute top-3 left-3 text-3xl">' + (SPORT_EMOJI[c.sport] || "🎾") + "</div>";
    if (c.indoor_label) html += '<div class="absolute top-3 right-3 text-xs bg-white/15 rounded-full px-2 py-1">' + esc(c.indoor_label) + "</div>";
    html += '<div class="absolute bottom-3 left-3 right-3 font-bold text-lg leading-tight line-clamp-2">' + esc(c.name) + "</div></a>";
    html += '<div class="p-4 flex flex-col gap-2 flex-1">';
    if (c.metro) html += '<div class="text-sm text-gray-700">🚇 ' + esc(c.metro) + "</div>";
    if (c.address) html += '<div class="text-sm text-gray-500 line-clamp-1">📍 ' + esc(c.address) + "</div>";
    html += '<div class="flex flex-wrap gap-x-3 gap-y-1 text-sm text-gray-600">';
    if (p) html += '<span class="font-semibold text-ink">💰 ' + esc(p) + "</span>";
    if (c.surface_label) html += "<span>🏟 " + esc(c.surface_label) + "</span>";
    html += "</div>";
    html += '<div class="mt-auto pt-3 flex flex-wrap gap-2">';
    if (c.phone) html += '<a href="tel:' + esc(c.phone) + '" class="px-3 py-1.5 rounded-lg bg-gray-100 hover:bg-gray-200 text-sm font-medium">📞 Позвонить</a>';
    if (c.website) html += '<a href="' + esc(c.website) + '" target="_blank" rel="noopener" class="px-3 py-1.5 rounded-lg bg-brand text-white hover:bg-brand-dark text-sm font-medium">🌐 Забронировать</a>';
    if (c.lat != null && c.lon != null) html += '<button type="button" class="js-show-on-map px-3 py-1.5 rounded-lg bg-gray-100 hover:bg-gray-200 text-sm font-medium">📍 На карте</button>';
    html += "</div></div></article>";
    var tmp = document.createElement("div");
    tmp.innerHTML = html.trim();
    return tmp.firstChild;
  }

  // --- «Показать ещё» ---
  if (loadMore) {
    loadMore.addEventListener("click", function () {
      var offset = parseInt(loadMore.dataset.offset, 10);
      var limit = parseInt(loadMore.dataset.limit, 10);
      loadMore.disabled = true;
      loadMore.textContent = "Загружаю…";
      var url = "/api/courts?" + (cfg.query ? cfg.query + "&" : "") + "offset=" + offset + "&limit=" + limit;
      fetch(url).then(function (r) { return r.json(); }).then(function (data) {
        (data.items || []).forEach(function (c) { cards.appendChild(buildCard(c)); });
        offset += (data.items || []).length;
        if (data.has_more) {
          loadMore.dataset.offset = offset;
          loadMore.disabled = false;
          loadMore.textContent = "Показать ещё " + limit;
        } else {
          loadMore.remove();
        }
      }).catch(function () {
        loadMore.disabled = false;
        loadMore.textContent = "Показать ещё " + limit;
      });
    });
  }

  // --- Переключатель список/карта ---
  var mapInited = false;
  function showList() {
    listView.classList.remove("hidden");
    mapView.classList.add("hidden");
    btnList.classList.add("bg-white", "shadow-sm");
    btnMap.classList.remove("bg-white", "shadow-sm");
  }
  function showMap() {
    listView.classList.add("hidden");
    mapView.classList.remove("hidden");
    btnMap.classList.add("bg-white", "shadow-sm");
    btnList.classList.remove("bg-white", "shadow-sm");
    initMap();
  }
  if (btnList) btnList.addEventListener("click", showList);
  if (btnMap) btnMap.addEventListener("click", showMap);

  // --- Карта Яндекса ---
  var ymap = null, placemarks = {};
  function initMap() {
    if (mapInited || !cfg.hasYandex || typeof ymaps === "undefined") return;
    mapInited = true;
    ymaps.ready(function () {
      ymap = new ymaps.Map("map", { center: [55.751244, 37.618423], zoom: 10, controls: ["zoomControl", "geolocationControl"] });
      var url = "/api/courts/map" + (cfg.query ? "?" + cfg.query : "");
      fetch(url).then(function (r) { return r.json(); }).then(function (data) {
        var bounds = [];
        (data.items || []).forEach(function (c) {
          if (c.lat == null || c.lon == null) return;
          var pm = new ymaps.Placemark([c.lat, c.lon], {
            balloonContentHeader: '<a href="' + c.url + '">' + esc(c.name) + "</a>",
            balloonContentBody: (c.metro ? "🚇 " + esc(c.metro) + "<br>" : "") + (priceText(c) || ""),
          }, { preset: "islands#greenSportIcon" });
          ymap.geoObjects.add(pm);
          placemarks[c.id] = pm;
          bounds.push([c.lat, c.lon]);
        });
        if (bounds.length) ymap.setBounds(ymap.geoObjects.getBounds(), { checkZoomRange: true, zoomMargin: 40 });
      });
    });
  }

  // «На карте» у карточки → показать карту и сфокусировать пин.
  document.addEventListener("click", function (e) {
    var btn = e.target.closest(".js-show-on-map");
    if (!btn) return;
    var card = btn.closest(".court-card");
    var id = card && card.dataset.id;
    var lat = card && parseFloat(card.dataset.lat), lon = card && parseFloat(card.dataset.lon);
    showMap();
    if (!cfg.hasYandex) return;
    ymaps.ready(function () {
      var go = function () {
        if (!ymap) return setTimeout(go, 150);
        ymap.setCenter([lat, lon], 16, { duration: 300 });
        if (placemarks[id]) placemarks[id].balloon.open();
      };
      go();
    });
  });
})();
