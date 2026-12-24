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
    more: document.getElementById("more"),
    nearby: document.getElementById("nearby"),
    favFilter: document.getElementById("fav-filter"),
    favCount: document.getElementById("fav-count"),
    note: document.getElementById("nearby-note")
  };
  if (!el.map) return;

  var PAGE = 60;
  var DEFAULT_NOTE = el.note ? el.note.textContent : "";
  var FAV_KEY = "qlocal.favs.v1";
  var manifest = null;
  var catLabel = {};
  var current = null;      // {c:[], d:[], i:[]}
  var isPartial = false;   // 동 하나만 불러온 상태
  var map = null, cluster = null, defaultIcon = null;
  var lastRows = [];
  var shown = 0;
  var debounceTimer = null;
  var allFavs = [];        // 모든 도시의 단골 (localStorage)
  var favAvailable = true;
  var favFilterActive = false;
  var nearbyActive = false;
  var userPos = null;      // {lat, lng}
  var targetRow = null;    // 공유 딥링크(?store=)로 찾은 가게
  var pendingStore = "";   // 주소의 ?store= 값

  function fmt(n) { return Number(n).toLocaleString("ko-KR"); }

  function showMsg(text) {
    el.msg.hidden = false;
    el.msg.textContent = text;
  }

  function setNote(text) {
    if (!el.note) return;
    el.note.textContent = text;
  }

  function fetchJson(url) {
    return fetch(url, { cache: "force-cache" }).then(function (res) {
      if (!res.ok) throw new Error("HTTP " + res.status);
      return res.json();
    });
  }

  // ── 단골 저장 (localStorage) ────────────────────────────────────
  function readAllFavs() {
    try {
      var raw = window.localStorage.getItem(FAV_KEY);
      var arr = raw ? JSON.parse(raw) : [];
      return Array.isArray(arr) ? arr : [];
    } catch (e) {
      favAvailable = false;
      return [];
    }
  }

  function writeAllFavs(arr) {
    try {
      window.localStorage.setItem(FAV_KEY, JSON.stringify(arr));
      return true;
    } catch (e) {
      favAvailable = false;
      return false;
    }
  }

  function favKey(row) { return CITY + "|" + row[2] + "|" + (row[5] || ""); }
  function isFav(row) {
    var k = favKey(row);
    for (var i = 0; i < allFavs.length; i++) {
      if (allFavs[i] && allFavs[i].key === k) return true;
    }
    return false;
  }
  function cityFavCount() {
    var n = 0;
    for (var i = 0; i < allFavs.length; i++) {
      if (allFavs[i] && allFavs[i].city === CITY) n++;
    }
    return n;
  }
  function updateFavCount() {
    if (el.favCount) el.favCount.textContent = "(" + cityFavCount() + ")";
  }

  function setFavBtn(node, row) {
    var on = isFav(row);
    node.setAttribute("aria-pressed", on ? "true" : "false");
    node.textContent = on ? "★" : "☆";
    node.setAttribute("aria-label", (on ? "단골 해제: " : "단골 저장: ") + row[2]);
    node.title = on ? "단골 해제" : "단골 저장";
  }

  function setPopFav(node, row) {
    var on = isFav(row);
    node.setAttribute("aria-pressed", on ? "true" : "false");
    node.textContent = on ? "★ 단골 해제" : "☆ 단골 저장";
  }

  function refreshFavButtons() {
    var nodes = document.querySelectorAll(".fav-btn");
    for (var i = 0; i < nodes.length; i++) {
      if (nodes[i]._row) setFavBtn(nodes[i], nodes[i]._row);
    }
    var pops = document.querySelectorAll(".pop-fav");
    for (var j = 0; j < pops.length; j++) {
      if (pops[j]._row) setPopFav(pops[j], pops[j]._row);
    }
  }

  function toggleFav(row) {
    if (!favAvailable) {
      setNote("이 브라우저에서는 단골 저장을 쓸 수 없어요. 저장 공간이 막혀 있는지 확인해 주세요.");
      return;
    }
    var k = favKey(row);
    var idx = -1;
    for (var i = 0; i < allFavs.length; i++) {
      if (allFavs[i] && allFavs[i].key === k) { idx = i; break; }
    }
    var added = idx < 0;
    if (added) {
      allFavs.push({
        key: k, city: CITY, name: row[2], addr: row[5] || "",
        lat: row[0], lng: row[1],
        dong: current && current.d ? (current.d[row[4]] || "") : "",
        cat: current && current.c ? (current.c[row[3]] || "") : "",
        catLabel: current && current.c ? (catLabel[current.c[row[3]]] || "") : "",
        savedAt: Date.now()
      });
    } else {
      allFavs.splice(idx, 1);
    }
    if (!writeAllFavs(allFavs)) {
      setNote("저장 공간을 쓸 수 없어 단골을 저장하지 못했어요.");
      return;
    }
    updateFavCount();
    refreshFavButtons();
    if (favFilterActive) apply(false);
    if (added) {
      setNote("☆ " + row[2] + "을(를) 단골로 저장했어요. [☆ 내 단골] 버튼으로 저장한 가게만 모아 볼 수 있습니다.");
    } else {
      setNote(row[2] + "을(를) 단골에서 해제했어요.");
    }
  }

  function onFavFilter() {
    if (!favAvailable) {
      setNote("이 브라우저에서는 단골 저장을 쓸 수 없어요.");
      return;
    }
    if (!favFilterActive) {
      if (cityFavCount() === 0) {
        if (el.favFilter) el.favFilter.setAttribute("aria-pressed", "false");
        setNote("아직 저장한 단골이 없습니다. 가게 오른쪽의 ☆를 누르면 단골로 저장할 수 있어요.");
        return;
      }
      favFilterActive = true;
    } else {
      favFilterActive = false;
    }
    if (el.favFilter) el.favFilter.setAttribute("aria-pressed", favFilterActive ? "true" : "false");
    apply(true);
    setNote(favFilterActive
      ? "☆ 내 단골로 저장한 " + cityFavCount() + "곳만 보여 주고 있어요."
      : "단골 필터를 껐어요. 전체 가맹점을 표시합니다.");
  }

  // ── 내 주변 거리순 ─────────────────────────────────────────────
  function haversine(lat1, lng1, lat2, lng2) {
    var R = 6371000;
    var rad = Math.PI / 180;
    var dLat = (lat2 - lat1) * rad;
    var dLng = (lng2 - lng1) * rad;
    var a = Math.sin(dLat / 2) * Math.sin(dLat / 2) +
            Math.cos(lat1 * rad) * Math.cos(lat2 * rad) * Math.sin(dLng / 2) * Math.sin(dLng / 2);
    return 2 * R * Math.asin(Math.min(1, Math.sqrt(a)));
  }

  function fmtDist(m) {
    if (m < 1000) {
      var r = Math.round(m / 10) * 10;
      if (r < 10) r = 10;
      return "약 " + r + "m";
    }
    return (m / 1000).toFixed(1) + "km";
  }

  function storeShareUrl(row) {
    var id = row && row[6] ? String(row[6]) : "";
    var path = location.pathname;
    if (path.charAt(path.length - 1) !== "/") path += "/";
    return location.origin + path + "?store=" + encodeURIComponent(id);
  }

  function shareRow(row) {
    var url = storeShareUrl(row);
    var title = row[2] + (row[5] ? " — " + row[5] : "");
    if (window.qlShare) {
      window.qlShare(url, title);
      return;
    }
    if (navigator.share) {
      navigator.share({ title: row[2], text: title, url: url }).catch(function () {});
      return;
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(url).then(function () {
        if (window.qlToast) window.qlToast("링크가 복사됐어요");
      }, function () {});
    }
  }

  function computeDistances() {
    if (!userPos || !current) return;
    for (var i = 0; i < current.i.length; i++) {
      var r = current.i[i];
      if (r[0] == null || r[1] == null) { r._d = null; continue; }
      r._d = haversine(userPos.lat, userPos.lng, r[0], r[1]);
    }
  }

  function onNearby() {
    if (!el.nearby) return;
    if (nearbyActive) {
      nearbyActive = false;
      el.nearby.setAttribute("aria-pressed", "false");
      setNote("거리순 정렬을 껐어요.");
      apply(true);
      return;
    }
    if (!navigator.geolocation) {
      setNote("이 브라우저는 위치 기능을 지원하지 않아요. 아래 동네 선택에서 가까운 동네를 골라 보세요.");
      if (el.dong) el.dong.focus();
      return;
    }
    setNote("현재 위치를 확인하는 중…");
    navigator.geolocation.getCurrentPosition(function (pos) {
      userPos = { lat: pos.coords.latitude, lng: pos.coords.longitude };
      ensureAll().then(function () {
        computeDistances();
        nearbyActive = true;
        el.nearby.setAttribute("aria-pressed", "true");
        var noCoord = 0, rows = current.i;
        for (var i = 0; i < rows.length; i++) if (rows[i][0] == null || rows[i][1] == null) noCoord++;
        setNote("현재 위치에서 가까운 순으로 정렬했어요" +
          (noCoord ? " (위치 좌표가 없는 " + fmt(noCoord) + "곳은 맨 뒤)" : "") +
          ". 위치는 기기 밖으로 보내지 않습니다.");
        apply(true);
      }).catch(function (e) {
        setNote("가맹점 데이터를 불러오지 못했어요: " + e.message);
      });
    }, function (err) {
      var code = err && err.code;
      if (code === 1) {
        setNote("위치 권한이 거부돼 거리순을 쓸 수 없어요. 아래 동네 선택에서 가까운 동네를 골라 보세요.");
      } else if (code === 3) {
        setNote("위치 확인 시간이 지났어요. 다시 눌러 보거나 아래 동네 선택으로 찾아보세요.");
      } else {
        setNote("지금은 위치를 확인할 수 없어요. 아래 동네 선택으로 가까운 동네를 골라 보세요.");
      }
      if (el.dong) el.dong.focus();
    }, { enableHighAccuracy: false, timeout: 8000, maximumAge: 300000 });
  }

  // ── 지도 ────────────────────────────────────────────────────────
  function ensureAll() {
    if (current && !isPartial) return Promise.resolve(current);
    return fetchJson(BASE + "data/" + CITY + "/" + manifest.all).then(function (data) {
      current = data;
      isPartial = false;
      if (nearbyActive && userPos) computeDistances();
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
    wrap.appendChild(name);
    wrap.appendChild(cat);
    if (nearbyActive && userPos && row._d != null) {
      var dist = document.createElement("span");
      dist.className = "pop-dist";
      dist.textContent = "내 위치에서 " + fmtDist(row._d);
      wrap.appendChild(dist);
    }
    wrap.appendChild(addr);
    var link = document.createElement("a");
    link.className = "pop-link";
    link.target = "_blank";
    link.rel = "noopener";
    link.textContent = "네이버지도에서 찾기 ↗";
    link.href = "https://map.naver.com/p/search/" + encodeURIComponent(row[2] + " " + (row[5] || ""));
    wrap.appendChild(link);
    var favBtn = document.createElement("button");
    favBtn.type = "button";
    favBtn.className = "pop-fav";
    favBtn._row = row;
    setPopFav(favBtn, row);
    favBtn.addEventListener("click", function (ev) {
      ev.preventDefault();
      toggleFav(row);
      setPopFav(favBtn, row);
    });
    wrap.appendChild(favBtn);
    var shareBtn = document.createElement("button");
    shareBtn.type = "button";
    shareBtn.className = "pop-share";
    shareBtn.textContent = "공유";
    shareBtn.setAttribute("aria-label", row[2] + " 링크 공유하기");
    shareBtn.addEventListener("click", function (ev) {
      ev.preventDefault();
      shareRow(row);
    });
    wrap.appendChild(shareBtn);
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
    var base = current.i;
    var rows;
    if (!tokens.length && !cat && !dong && !favFilterActive) {
      rows = base.slice();
    } else {
      rows = base.filter(function (r) {
        var slug = current.c[r[3]];
        if (cat && slug !== cat) return false;
        if (favFilterActive && !isFav(r)) return false;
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
    if (nearbyActive && userPos) {
      rows.sort(function (a, b) {
        var da = a._d == null ? Infinity : a._d;
        var db = b._d == null ? Infinity : b._d;
        return da - db;
      });
    }
    if (targetRow) {
      var ti = rows.indexOf(targetRow);
      if (ti > 0) { rows.splice(ti, 1); rows.unshift(targetRow); }
    }
    return rows;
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
      var meta = document.createElement("span");
      meta.className = "store-meta";
      var badge = document.createElement("span");
      badge.className = "badge";
      badge.textContent = (current.d[r[4]] || "");
      meta.appendChild(badge);
      if (nearbyActive && userPos && r._d != null) {
        var dist = document.createElement("span");
        dist.className = "store-dist";
        dist.textContent = fmtDist(r._d);
        meta.appendChild(dist);
      }
      var addr = document.createElement("span");
      addr.className = "store-addr";
      addr.textContent = r[5] || "";
      btn.appendChild(b);
      btn.appendChild(meta);
      btn.appendChild(addr);
      btn.addEventListener("click", (function (row) { return function () { openStore(row); }; })(r));
      var fav = document.createElement("button");
      fav.type = "button";
      fav.className = "fav-btn";
      fav._row = r;
      setFavBtn(fav, r);
      fav.addEventListener("click", (function (row) { return function (ev) { ev.stopPropagation(); toggleFav(row); }; })(r));
      var actions = document.createElement("div");
      actions.className = "hit-actions";
      var share = document.createElement("button");
      share.type = "button";
      share.className = "share-btn hit-share";
      share.textContent = "공유";
      share.setAttribute("aria-label", r[2] + " 링크 공유하기");
      share.addEventListener("click", (function (row) { return function (ev) { ev.stopPropagation(); shareRow(row); }; })(r));
      actions.appendChild(share);
      actions.appendChild(fav);
      li.appendChild(btn);
      li.appendChild(actions);
      if (targetRow && r === targetRow) li.classList.add("is-target");
      frag.appendChild(li);
    }
    el.list.appendChild(frag);
    shown = end;
    el.more.hidden = shown >= rows.length;
    if (rows.length === 0) {
      var empty = document.createElement("li");
      empty.className = "empty-row";
      if (favFilterActive && cityFavCount() === 0) {
        empty.textContent = "저장한 단골이 없습니다. 가게 오른쪽의 ☆를 눌러 단골을 저장해 보세요.";
      } else if (favFilterActive) {
        empty.textContent = "조건에 맞는 단골이 없습니다. 검색어나 필터를 바꿔 보세요.";
      } else {
        empty.textContent = "조건에 맞는 가맹점이 없습니다. 검색어를 바꾸거나 필터를 초기화해 보세요.";
      }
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
    var extra = "";
    if (nearbyActive && userPos) extra += " · 내 위치에서 가까운 순";
    if (favFilterActive) extra += " · 내 단골만";
    el.status.innerHTML = "표시 중: <b>" + fmt(rows.length) + "곳</b> / 전체 " + fmt(total) + "곳" + extra;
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
      } else if (fit && nearbyActive && userPos) {
        map.setView([userPos.lat, userPos.lng], 14);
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
    favFilterActive = false;
    if (el.favFilter) el.favFilter.setAttribute("aria-pressed", "false");
    nearbyActive = false;
    if (el.nearby) el.nearby.setAttribute("aria-pressed", "false");
    setNote(DEFAULT_NOTE);
    var p = ensureAll();
    p.then(function () { syncUrl(); apply(true); });
  }

  function bindUI() {
    el.q.addEventListener("input", applyDebounced);
    el.cat.addEventListener("change", function () { syncUrl(); apply(true); });
    el.dong.addEventListener("change", onDongChange);
    el.reset.addEventListener("click", resetAll);
    el.more.addEventListener("click", function () { renderList(false); });
    if (el.nearby) el.nearby.addEventListener("click", onNearby);
    if (el.favFilter) el.favFilter.addEventListener("click", onFavFilter);
  }

  function readUrl() {
    var p = new URLSearchParams(location.search);
    var q = p.get("q") || "";
    var cat = p.get("cat") || "";
    var dong = p.get("dong") || "";
    var store = p.get("store") || "";
    el.q.value = q;
    if (cat && Array.prototype.some.call(el.cat.options, function (o) { return o.value === cat; })) el.cat.value = cat;
    if (dong && Array.prototype.some.call(el.dong.options, function (o) { return o.value === dong; })) el.dong.value = dong;
    return { q: q, cat: cat, dong: dong, store: store };
  }

  function handleDeepLink(sid) {
    ensureAll().then(function () {
      var rows = current.i;
      var found = null;
      for (var i = 0; i < rows.length; i++) {
        if (String(rows[i][6]) === String(sid)) { found = rows[i]; break; }
      }
      if (!found) {
        el.status.textContent = "공유된 가게를 찾지 못했습니다.";
        if (el.msg) showMsg("공유 링크의 가게를 찾을 수 없어요. 가맹점 목록이 바뀌었거나 주소가 바뀐 가게일 수 있습니다. 아래 지도와 목록에서 다른 가게를 찾아보세요.");
        setNote("공유 링크의 가게를 찾지 못해 전체 가맹점을 보여 주고 있습니다.");
        apply(false);
        return;
      }
      el.q.value = "";
      el.cat.value = "";
      el.dong.value = "";
      favFilterActive = false;
      nearbyActive = false;
      if (el.favFilter) el.favFilter.setAttribute("aria-pressed", "false");
      if (el.nearby) el.nearby.setAttribute("aria-pressed", "false");
      if (el.msg) el.msg.hidden = true;
      targetRow = found;
      apply(true);
      openStore(found);
      setNote("공유된 가게를 지도에서 보여 주고 있어요: " + found[2]);
      el.status.textContent = "공유된 가게: " + found[2] + " · 전체 " + fmt(manifest.total) + "곳 중";
    }).catch(function (e) {
      el.status.textContent = "가맹점 데이터를 불러오지 못했습니다.";
      showMsg("공유된 가게 정보를 불러오지 못했습니다 (" + e.message + ").");
    });
  }

  function start() {
    allFavs = readAllFavs();
    el.status.textContent = "가맹점 데이터를 불러오는 중…";
    fetchJson(BASE + "data/" + CITY + "/manifest.json").then(function (m) {
      manifest = m;
      (m.cats || []).forEach(function (c) { catLabel[c.slug] = c.label; });
      var initial = readUrl();
      pendingStore = initial.store || "";
      initMap();
      bindUI();
      updateFavCount();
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
      if (pendingStore) {
        handleDeepLink(pendingStore);
      } else {
        apply(false);
      }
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
