/* 퀵툴즈 로컬 — 생활 공공데이터 6종: 지도(Leaflet) · 필터 · 검색 · 내 주변 거리순
   서버가 렌더링한 목록(HTML)은 자바스크립트 없이도 그대로 보이고,
   이 스크립트는 지도 마커·필터·거리순 정렬만 붙인다. 위치는 브라우저 안 계산에만 쓴다. */
(function () {
  "use strict";

  var PAGE = 24;      // 목록 처음에 보여 줄 카드 수
  var ROWS = 30;      // 표 처음에 보여 줄 행 수

  function num(v) {
    var n = Number(v);
    return isFinite(n) && v !== "" && v !== null ? n : null;
  }
  function won(v) {
    var n = Number(v);
    if (!isFinite(n)) return String(v);
    return Math.round(n).toLocaleString("ko-KR") + "원";
  }
  function hours(sp) {
    if (!sp) return "";
    if (sp[0] === "24시간") return "24시간";
    return (sp[0] || "") + "~" + (sp[1] || "");
  }
  function el(tag, cls, txt) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (txt !== undefined && txt !== null && txt !== "") e.textContent = txt;
    return e;
  }
  function pick(obj, path) {
    if (!path) return (obj && obj.items) || [];
    var cur = obj, parts = path.split(".");
    for (var i = 0; i < parts.length; i++) {
      if (cur == null) return [];
      cur = cur[parts[i]];
    }
    return cur || [];
  }
  function distKm(aLat, aLng, bLat, bLng) {
    var R = 6371, r = Math.PI / 180;
    var dLat = (bLat - aLat) * r, dLng = (bLng - aLng) * r;
    var x = Math.sin(dLat / 2) * Math.sin(dLat / 2) +
      Math.cos(aLat * r) * Math.cos(bLat * r) * Math.sin(dLng / 2) * Math.sin(dLng / 2);
    return 2 * R * Math.asin(Math.sqrt(x));
  }

  // ── 지도 말풍선 — 종류별
  function popupNode(kind, it) {
    var box = el("div", "pd-pop");
    box.appendChild(el("strong", "", it.n || ""));
    function line(txt, cls) {
      if (txt) box.appendChild(el("span", cls || "pop-addr", txt));
    }
    if (kind === "goodprice") {
      if (it.i) box.appendChild(el("span", "badge pop-cat", it.i));
      if (it.lc) box.appendChild(el("span", "badge pd-badge pd-badge--lc pop-cat", "지역화폐 가능"));
      line(it.a);
      (it.m || []).forEach(function (m) {
        line(m[0] + " — " + (typeof m[1] === "number" ? won(m[1]) : m[1]), "pd-pop-menu");
      });
    } else if (kind === "parking") {
      box.appendChild(el("span", "badge pop-cat", (it.fee || "") + " · " + (it.ty || "")));
      line(it.a);
      var fee = it.fee === "무료" ? "무료" : (it.bc != null ? "기본 " + it.bt + "분 " + won(it.bc) : (it.fee || ""));
      line("요금: " + fee);
      var hrs = [];
      if (it.wd) hrs.push("평일 " + hours(it.wd));
      if (it.sat) hrs.push("토 " + hours(it.sat));
      if (it.hol) hrs.push("공휴일 " + hours(it.hol));
      if (hrs.length) line("운영: " + hrs.join(" · "));
      if (it.org) line(it.org + (it.tel ? " · " + it.tel : ""));
    } else if (kind === "ev") {
      box.appendChild(el("span", "badge pop-cat", "한전"));
      line((it.a || "") + (it.d ? " " + it.d : ""));
      line("이용시간: " + (it.h || "정보 없음"));
      if (it.tel) line("문의: " + it.tel);
    } else if (kind === "night-clinic") {
      box.appendChild(el("span", "badge pop-cat", it.g || "달빛어린이병원"));
      line(it.a);
      if (it.tel) line("대표전화: " + it.tel);
      line(it.own ? "이 도시" : (it.city + " · 약 " + it.km + "km"));
    } else if (kind === "library") {
      box.appendChild(el("span", "badge pop-cat", it.ty || "도서관"));
      line(it.a);
      line("평일 " + hours(it.wd) + (it.sat ? " · 토 " + hours(it.sat) : ""));
      if (it.tel) line("문의: " + it.tel);
    } else if (kind === "bins") {
      box.appendChild(el("span", "badge pop-cat", "의류수거함"));
      line(it.a + (it.dtl ? " (" + it.dtl + ")" : ""));
      if (it.org) line(it.org);
    }
    return box;
  }

  // ── 필터 스코프 ([data-pd-scope] 안: 필터 도구 + 지도 + 카드 목록)
  function Scope(scopeEl) {
    this.el = scopeEl;
    this.items = Array.prototype.slice.call(scopeEl.querySelectorAll(".pd-list [data-pd-item]"));
    this.chips = Array.prototype.slice.call(scopeEl.querySelectorAll(".pd-tools [data-pd-f]"));
    this.q = scopeEl.querySelector(".pd-tools [data-pd-q]");
    this.more = scopeEl.querySelector("[data-pd-more]");
    this.countEl = scopeEl.querySelector(".pd-tools [data-pd-count]");
    this.nearBtn = scopeEl.querySelector("[data-pd-near]");
    this.f = "";
    this.limit = PAGE;
    this.near = false;
    this.pos = null;
    this.markers = [];      // {index, marker, row}
    this.cluster = null;
    this.map = null;
  }

  Scope.prototype.matches = function (row, f, q) {
    if (f && (row.getAttribute("data-g") || "") !== f) return false;
    if (q && (row.getAttribute("data-t") || "").toLowerCase().indexOf(q) < 0) return false;
    return true;
  };

  Scope.prototype.apply = function (resetLimit) {
    if (resetLimit) this.limit = PAGE;
    var q = this.q ? this.q.value.trim().toLowerCase() : "";
    var matched = [], vis = 0;
    for (var i = 0; i < this.items.length; i++) {
      var it = this.items[i];
      if (this.matches(it, this.f, q)) {
        matched.push(it);
        if (vis < this.limit) { it.hidden = false; vis++; }
        else it.hidden = true;
      } else {
        it.hidden = true;
      }
    }
    if (this.more) {
      this.more.hidden = matched.length <= this.limit;
      this.more.textContent = "더 보기 (" + Math.max(0, matched.length - this.limit).toLocaleString("ko-KR") + "곳 남음)";
    }
    if (this.countEl) {
      this.countEl.textContent = (q || this.f)
        ? matched.length.toLocaleString("ko-KR") + "곳 / 전체 " + this.items.length.toLocaleString("ko-KR") + "곳"
        : "총 " + this.items.length.toLocaleString("ko-KR") + "곳";
    }
    // 지도 마커도 같은 조건으로
    for (var j = 0; j < this.markers.length; j++) {
      var m = this.markers[j];
      var ok = m.row ? this.matches(m.row, this.f, q) : true;
      if (!this.cluster) continue;
      var has = this.cluster.hasLayer(m.marker);
      if (ok && !has) this.cluster.addLayer(m.marker);
      if (!ok && has) this.cluster.removeLayer(m.marker);
    }
    if (this.near && this.pos) this.sortNear();
  };

  Scope.prototype.sortNear = function () {
    if (!this.pos) return;
    var lat = this.pos.lat, lng = this.pos.lng;
    var rows = this.items.slice();
    rows.forEach(function (it) {
      var a = num(it.getAttribute("data-la")), b = num(it.getAttribute("data-ln"));
      it._dist = (a != null && b != null) ? distKm(lat, lng, a, b) : Infinity;
      var box = it.querySelector(".pd-dist");
      if (box) {
        if (isFinite(it._dist)) {
          box.hidden = false;
          box.textContent = it._dist < 1 ? Math.round(it._dist * 1000) + "m" : it._dist.toFixed(1) + "km";
        } else {
          box.hidden = true;
        }
      }
    });
    rows.sort(function (x, y) { return (x._dist || Infinity) - (y._dist || Infinity); });
    var list = this.items[0] ? this.items[0].parentNode : null;
    if (!list) return;
    for (var i = 0; i < rows.length; i++) list.appendChild(rows[i]);
  };

  var SCOPES = [];

  function initScopes() {
    var scopes = Array.prototype.slice.call(document.querySelectorAll("[data-pd-scope]"));
    scopes.forEach(function (sc) {
      var S = new Scope(sc);
      if (!S.items.length) return;
      S.chips.forEach(function (c) {
        c.addEventListener("click", function () {
          S.chips.forEach(function (x) { x.classList.remove("is-on"); x.setAttribute("aria-pressed", "false"); });
          c.classList.add("is-on"); c.setAttribute("aria-pressed", "true");
          S.f = c.getAttribute("data-pd-f") || "";
          S.apply(true);
        });
        c.setAttribute("aria-pressed", c.classList.contains("is-on") ? "true" : "false");
      });
      if (S.q) S.q.addEventListener("input", function () { S.apply(true); });
      if (S.more) S.more.addEventListener("click", function () { S.limit += PAGE; S.apply(false); });
      if (S.nearBtn) {
        S.nearBtn.addEventListener("click", function () {
          if (S.near) {
            S.near = false; S.pos = null;
            S.nearBtn.setAttribute("aria-pressed", "false");
            S.nearBtn.textContent = "내 주변 거리순";
            S.apply(false);
            return;
          }
          if (!navigator.geolocation) { alert("이 브라우저에서는 위치 기능을 사용할 수 없습니다."); return; }
          S.nearBtn.textContent = "위치 확인 중…";
          navigator.geolocation.getCurrentPosition(function (p) {
            S.near = true; S.pos = { lat: p.coords.latitude, lng: p.coords.longitude };
            S.nearBtn.setAttribute("aria-pressed", "true");
            S.nearBtn.textContent = "거리순 정렬 끄기";
            S.apply(false);
          }, function () {
            S.nearBtn.textContent = "내 주변 거리순";
            alert("위치 권한을 허용하지 않아 거리순 정렬을 할 수 없습니다. 목록은 그대로 볼 수 있습니다.");
          }, { enableHighAccuracy: false, timeout: 8000, maximumAge: 300000 });
        });
      }
      S.apply(false);
      SCOPES.push(S);
    });
  }

  // ── 표 필터 ([data-pd-tscope] 안: 검색·구분 칩·더보기)
  function initTables() {
    var ts = Array.prototype.slice.call(document.querySelectorAll("[data-pd-tscope]"));
    ts.forEach(function (box) {
      var rows = Array.prototype.slice.call(box.querySelectorAll("tbody tr[data-pd-row]"));
      var q = box.querySelector("[data-pd-tq]");
      var chips = Array.prototype.slice.call(box.querySelectorAll("[data-pd-tf]"));
      var more = box.querySelector("[data-pd-tmore]");
      var countEl = box.querySelector("[data-pd-tcount]");
      var limit = ROWS, f = "";
      function run(reset) {
        if (reset) limit = ROWS;
        var s = q ? q.value.trim().toLowerCase() : "";
        var n = 0, vis = 0;
        rows.forEach(function (r) {
          var ok = !f || (r.getAttribute("data-g") || "") === f;
          if (ok && s) ok = (r.getAttribute("data-t") || "").toLowerCase().indexOf(s) >= 0;
          if (ok) {
            n++;
            if (vis < limit) { r.hidden = false; vis++; } else r.hidden = true;
          } else r.hidden = true;
        });
        if (more) {
          more.hidden = n <= limit;
          more.textContent = "더 보기 (" + Math.max(0, n - limit).toLocaleString("ko-KR") + "개 남음)";
        }
        if (countEl) countEl.textContent = (s || f)
          ? n.toLocaleString("ko-KR") + "개 / 전체 " + rows.length.toLocaleString("ko-KR") + "개"
          : "총 " + rows.length.toLocaleString("ko-KR") + "개";
      }
      if (q) q.addEventListener("input", function () { run(true); });
      chips.forEach(function (c) {
        c.addEventListener("click", function () {
          chips.forEach(function (x) { x.classList.remove("is-on"); });
          c.classList.add("is-on");
          f = c.getAttribute("data-pd-tf") || "";
          run(true);
        });
      });
      if (more) more.addEventListener("click", function () { limit += ROWS; run(false); });
      run(false);
    });
  }

  // ── 지도 (data-pd-map)
  function showMsg(mapEl, msg) {
    var box = mapEl.parentNode;
    var m = box ? box.querySelector(".pd-map-msg") : null;
    if (!m) return;
    m.textContent = msg;
    m.hidden = false;
  }

  function initMaps() {
    var maps = Array.prototype.slice.call(document.querySelectorAll("[data-pd-map]"));
    if (!maps.length) return;
    if (!window.L) {
      maps.forEach(function (m) { showMsg(m, "지도를 불러오지 못했습니다. 아래 목록은 그대로 볼 수 있습니다."); });
      return;
    }
    maps.forEach(function (mapEl) {
      var src = mapEl.getAttribute("data-src");
      var kind = mapEl.getAttribute("data-kind") || "";
      var path = mapEl.getAttribute("data-path") || "";
      var center = (mapEl.getAttribute("data-center") || "37.55,127.1").split(",").map(Number);
      var zoom = Number(mapEl.getAttribute("data-zoom") || 11);
      var iconBase = src.replace(/data\/public\/.*$/, "");
      var scopeEl = mapEl.closest ? mapEl.closest("[data-pd-scope]") : null;
      var S = null;
      if (scopeEl) {
        for (var i = 0; i < SCOPES.length; i++) {
          if (SCOPES[i].el === scopeEl) { S = SCOPES[i]; break; }
        }
      }
      var map = L.map(mapEl, { center: center, zoom: zoom, scrollWheelZoom: false, zoomControl: true });
      L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 19,
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors'
      }).addTo(map);
      map.on("focus", function () { map.scrollWheelZoom.enable(); });
      map.on("blur", function () { map.scrollWheelZoom.disable(); });
      var group = L.markerClusterGroup ? L.markerClusterGroup({
        chunkedLoading: true, showCoverageOnHover: false, maxClusterRadius: 55,
        spiderfyOnMaxZoom: false, removeOutsideVisibleBounds: true
      }) : L.layerGroup();
      map.addLayer(group);
      if (S) { S.map = map; S.cluster = group; }
      mapEl._pdMap = map;
      mapEl._group = group;

      var pinIcon = L.icon({
        iconUrl: iconBase + "assets/vendor/leaflet/marker-icon.png",
        iconRetinaUrl: iconBase + "assets/vendor/leaflet/marker-icon-2x.png",
        shadowUrl: iconBase + "assets/vendor/leaflet/marker-shadow.png",
        iconSize: [25, 41], iconAnchor: [12, 41], popupAnchor: [1, -34], shadowSize: [41, 41]
      });
      fetch(src).then(function (r) { return r.json(); }).then(function (data) {
        var items = pick(data, path) || [];
        var marks = [];
        var pts = [];
        for (var k = 0; k < items.length; k++) {
          var it = items[k];
          var la = num(it.la), ln = num(it.ln);
          if (la == null || ln == null) continue;
          var mk = L.marker([la, ln], { icon: pinIcon });
          mk.bindPopup(popupNode(kind, it), { maxWidth: 280 });
          group.addLayer(mk);
          pts.push([la, ln]);
          // 서버가 렌더링한 카드 목록과 JSON items는 같은 순서 → k번째 카드가 k번째 항목
          marks.push({ marker: mk, row: (S && S.items[k]) ? S.items[k] : null });
        }
        // 마커가 화면 밖으로 벗어나지 않도록 전체가 보이는 범위로 맞춘다
        if (pts.length === 1) {
          map.setView(pts[0], Math.max(zoom, 13), { animate: false });
        } else if (pts.length > 1) {
          map.fitBounds(L.latLngBounds(pts).pad(0.12), { animate: false, maxZoom: Math.max(zoom + 1, 13) });
        }
        if (S) {
          S.markers = marks;
          S.apply(false);
        }
      }).catch(function () {
        showMsg(mapEl, "지도 데이터를 불러오지 못했습니다. 아래 목록은 그대로 볼 수 있습니다.");
      });
    });
  }

  function start() {
    initScopes();
    initTables();
    initMaps();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();
