(function () {
  "use strict";
  var CITY = window.__CITY__ || (document.getElementById("map") || {}).dataset.city;
  var BASE = window.__BASE__ || "../";
  var el = {
    q: document.getElementById("q"),
    cat: document.getElementById("cat"),
    dong: document.getElementById("dong"),
    reset: document.getElementById("reset"),
    status: document.getElementById("status"),
    map: document.getElementById("map"),
    msg: document.getElementById("map-msg"),
    list: document.getElementById("list"),
    listCount: document.getElementById("list-count"),
    more: document.getElementById("more")
  };
  if (!el.map) return;

  var PAGE = 60;
  var manifest = null;
  var catLabel = {};
  var current = null;      // {c:[], d:[], i:[]}
  var isPartial = false;   // 동 하나만 불러온 상태
  var map = null, cluster = null, defaultIcon = null;
  var lastRows = [];
  var shown = 0;
  var debounceTimer = null;

  function fmt(n) { return Number(n).toLocaleString("ko-KR"); }

  function showMsg(text) {
    el.msg.hidden = false;
    el.msg.textContent = text;
  }

  function fetchJson(url) {
    return fetch(url, { cache: "force-cache" }).then(function (res) {
      if (!res.ok) throw new Error("HTTP " + res.status);
      return res.json();
    });
  }

  function ensureAll() {
    if (current && !isPartial) return Promise.resolve(current);
    return fetchJson(BASE + "data/" + CITY + "/" + manifest.all).then(function (data) {
      current = data;
      isPartial = false;
      return data;
    });
  }

  function initMap() {
    if (!window.L) {
      showMsg("지도를 불러오지 못했습니다. 아래 가맹점 목록은 그대로 볼 수 있습니다.");
      return;
    }
    defaultIcon = L.icon({
      iconUrl: BASE + "assets/vendor/leaflet/marker-icon.png",
      iconRetinaUrl: BASE + "assets/vendor/leaflet/marker-icon-2x.png",
      shadowUrl: BASE + "assets/vendor/leaflet/marker-shadow.png",
      iconSize: [25, 41], iconAnchor: [12, 41], popupAnchor: [1, -34], shadowSize: [41, 41]
    });
    map = L.map(el.map, {
      center: manifest.center,
      zoom: manifest.zoom,
      scrollWheelZoom: false,
      zoomControl: true
    });
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors'
    }).addTo(map);
    map.on("focus", function () { map.scrollWheelZoom.enable(); });
    map.on("blur", function () { map.scrollWheelZoom.disable(); });
    if (L.markerClusterGroup) {
      cluster = L.markerClusterGroup({
        chunkedLoading: true,
        showCoverageOnHover: false,
        maxClusterRadius: 60,
        spiderfyOnMaxZoom: false,
        removeOutsideVisibleBounds: true
      });
    } else {
      cluster = L.layerGroup();
    }
    map.addLayer(cluster);
  }

  function popupNode(row) {
    var wrap = document.createElement("div");
    var name = document.createElement("strong");
    name.textContent = row[2];
    var cat = document.createElement("span");
    cat.className = "badge pop-cat";
    cat.textContent = catLabel[current.c[row[3]]] || "";
    var addr = document.createElement("span");
    addr.className = "pop-addr";
    addr.textContent = row[5] || "";
    var link = document.createElement("a");
    link.className = "pop-link";
    link.target = "_blank";
    link.rel = "noopener";
    link.textContent = "네이버지도에서 찾기 ↗";
    link.href = "https://map.naver.com/p/search/" + encodeURIComponent(row[2] + " " + (row[5] || ""));
    wrap.appendChild(name);
    wrap.appendChild(cat);
    wrap.appendChild(addr);
    wrap.appendChild(link);
    return wrap;
  }

  function makeMarker(row) {
    var marker = L.marker([row[0], row[1]], { icon: defaultIcon, title: row[2], keyboard: false });
    marker.on("click", function () {
      marker.bindPopup(popupNode(row), { maxWidth: 260 }).openPopup();
    });
    return marker;
  }

  function openStore(row) {
    if (!map || row[0] == null) return;
    var ll = [row[0], row[1]];
    map.setView(ll, Math.max(map.getZoom(), 16));
    if (L.popup) {
      L.popup({ maxWidth: 260 }).setLatLng(ll).setContent(popupNode(row)).openOn(map);
    }
  }

  function filteredRows() {
    if (!current) return [];
    var q = (el.q.value || "").trim().toLowerCase();
    var tokens = q ? q.split(/\s+/) : [];
    var cat = el.cat.value;
    var dong = el.dong.value;
    var rows = current.i;
    if (!tokens.length && !cat && !dong) return rows;
    return rows.filter(function (r) {
      var slug = current.c[r[3]];
      if (cat && slug !== cat) return false;
      var dname = current.d[r[4]] || "";
      if (dong && dname !== dong) return false;
      if (tokens.length) {
        var hay = (r[2] + " " + (catLabel[slug] || "") + " " + dname + " " + (r[5] || "")).toLowerCase();
        for (var i = 0; i < tokens.length; i++) {
          if (hay.indexOf(tokens[i]) === -1) return false;
        }
      }
      return true;
    });
  }

  function renderList(reset) {
    if (reset) {
      shown = 0;
      el.list.textContent = "";
    }
    var rows = lastRows;
    var frag = document.createDocumentFragment();
    var end = Math.min(rows.length, shown + PAGE);
    for (var i = shown; i < end; i++) {
      var r = rows[i];
      var li = document.createElement("li");
      li.className = "hit-row";
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "store-hit";
      var b = document.createElement("b");
      b.textContent = r[2];
      var badge = document.createElement("span");
      badge.className = "badge";
      badge.textContent = (current.d[r[4]] || "");
      var addr = document.createElement("span");
      addr.className = "store-addr";
      addr.textContent = r[5] || "";
      btn.appendChild(b);
      btn.appendChild(badge);
      btn.appendChild(addr);
      btn.addEventListener("click", (function (row) { return function () { openStore(row); }; })(r));
      li.appendChild(btn);
      frag.appendChild(li);
    }
    el.list.appendChild(frag);
    shown = end;
    el.more.hidden = shown >= rows.length;
    if (rows.length === 0) {
      var empty = document.createElement("li");
      empty.className = "empty-row";
      empty.textContent = "조건에 맞는 가맹점이 없습니다. 검색어를 바꾸거나 필터를 초기화해 보세요.";
      el.list.appendChild(empty);
    }
  }

  function syncUrl() {
    var p = new URLSearchParams();
    var q = (el.q.value || "").trim();
    if (q) p.set("q", q);
    if (el.cat.value) p.set("cat", el.cat.value);
    if (el.dong.value) p.set("dong", el.dong.value);
    var qs = p.toString();
    try {
      history.replaceState(null, "", location.pathname + (qs ? "?" + qs : "") + location.hash);
    } catch (e) { /* ignore */ }
  }

  function apply(fit) {
    if (!current) return;
    var rows = filteredRows();
    lastRows = rows;
    var total = manifest.total;
    el.status.innerHTML = "표시 중: <b>" + fmt(rows.length) + "곳</b> / 전체 " + fmt(total) + "곳";
    el.listCount.textContent = fmt(rows.length) + "곳";
    renderList(true);

    if (map && cluster) {
      cluster.clearLayers();
      var ms = [];
      var minLat = 90, maxLat = -90, minLng = 180, maxLng = -180;
      var hasCoord = false;
      for (var i = 0; i < rows.length; i++) {
        var r = rows[i];
        if (r[0] == null || r[1] == null) continue;
        ms.push(makeMarker(r));
        hasCoord = true;
        if (r[0] < minLat) minLat = r[0];
        if (r[0] > maxLat) maxLat = r[0];
        if (r[1] < minLng) minLng = r[1];
        if (r[1] > maxLng) maxLng = r[1];
      }
      if (ms.length) cluster.addLayers(ms);
      var active = (el.q.value || "").trim() || el.cat.value || el.dong.value;
      if (fit && active && hasCoord) {
        if (rows.length === 1 || (minLat === maxLat && minLng === maxLng)) {
          map.setView([minLat, minLng], 16);
        } else {
          map.fitBounds([[minLat, minLng], [maxLat, maxLng]], { padding: [24, 24], maxZoom: 16 });
        }
      } else if (fit && !active) {
        map.setView(manifest.center, manifest.zoom);
      }
    }
  }

  function applyDebounced() {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(function () { syncUrl(); apply(true); }, 220);
  }

  function onDongChange() {
    if (isPartial) {
      ensureAll().then(function () {
        syncUrl(); apply(true);
      }).catch(function (e) { showMsg("가맹점 데이터를 불러오지 못했습니다: " + e.message); });
    } else {
      syncUrl(); apply(true);
    }
  }

  function resetAll() {
    el.q.value = "";
    el.cat.value = "";
    el.dong.value = "";
    var p = ensureAll();
    p.then(function () { syncUrl(); apply(true); });
  }

  function bindUI() {
    el.q.addEventListener("input", applyDebounced);
    el.cat.addEventListener("change", function () { syncUrl(); apply(true); });
    el.dong.addEventListener("change", onDongChange);
    el.reset.addEventListener("click", resetAll);
    el.more.addEventListener("click", function () { renderList(false); });
  }

  function readUrl() {
    var p = new URLSearchParams(location.search);
    var q = p.get("q") || "";
    var cat = p.get("cat") || "";
    var dong = p.get("dong") || "";
    el.q.value = q;
    if (cat && Array.prototype.some.call(el.cat.options, function (o) { return o.value === cat; })) el.cat.value = cat;
    if (dong && Array.prototype.some.call(el.dong.options, function (o) { return o.value === dong; })) el.dong.value = dong;
    return { q: q, cat: cat, dong: dong };
  }

  function start() {
    el.status.textContent = "가맹점 데이터를 불러오는 중…";
    fetchJson(BASE + "data/" + CITY + "/manifest.json").then(function (m) {
      manifest = m;
      (m.cats || []).forEach(function (c) { catLabel[c.slug] = c.label; });
      var initial = readUrl();
      initMap();
      bindUI();
      var dongObj = null;
      if (initial.dong) {
        dongObj = (m.dongs || []).filter(function (d) { return d.name === initial.dong; })[0];
      }
      if (dongObj) {
        return fetchJson(BASE + "data/" + CITY + "/" + dongObj.file).then(function (data) {
          current = data;
          isPartial = true;
        });
      }
      return ensureAll();
    }).then(function () {
      apply(false);
    }).catch(function (e) {
      el.status.textContent = "가맹점 데이터를 불러오지 못했습니다.";
      showMsg("가맹점 데이터를 불러오지 못했습니다 (" + e.message + "). 잠시 뒤 다시 열어 주세요.");
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
})();
