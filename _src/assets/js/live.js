/* 퀵툴즈 로컬 — 실시간 공공데이터 허브 (2026-12-26)
   필터·탭·표 정렬·입찰공고 검색·지하철 혼잡도. 외부 라이브러리 없음. */
(function () {
  "use strict";

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function comma(n) {
    return Number(n || 0).toLocaleString("ko-KR");
  }
  function fmtWon(v) {
    var x = Number(String(v || "").replace(/,/g, ""));
    if (!x) return "";
    if (x >= 100000000) return (x / 100000000).toFixed(1) + "억";
    if (x >= 10000) return comma(Math.floor(x / 10000)) + "만";
    return comma(x);
  }

  // ── 1. 탭 (황금연휴 연차 일수 등)
  var tabs = document.querySelectorAll("[data-lv-tab]");
  Array.prototype.forEach.call(tabs, function (btn) {
    btn.addEventListener("click", function () {
      var group = btn.closest(".lv-tabs") || document;
      Array.prototype.forEach.call(group.querySelectorAll("[data-lv-tab]"), function (b) {
        b.classList.remove("is-on");
        b.setAttribute("aria-selected", "false");
      });
      btn.classList.add("is-on");
      btn.setAttribute("aria-selected", "true");
      Array.prototype.forEach.call(group.parentNode.querySelectorAll(".lv-panel"), function (p) {
        p.classList.remove("is-on");
      });
      var target = document.getElementById(btn.getAttribute("data-lv-tab"));
      if (target) target.classList.add("is-on");
    });
  });

  // ── 2. 라이브 필터 (전시·공연 카드 목록)
  Array.prototype.forEach.call(document.querySelectorAll("[data-lv-filter]"), function (bar) {
    var scope = bar.closest("section") || document;
    var items = Array.prototype.slice.call(scope.querySelectorAll("[data-lv-item]"));
    if (!items.length) return;
    var qEl = bar.querySelector('[data-lv="q"]');
    var regionEl = bar.querySelector('[data-lv="region"]');
    var countEl = scope.querySelector("[data-lv-count]");
    var emptyEl = scope.querySelector("[data-lv-empty]");
    var state = { q: "", region: "all", kind: "all", status: "all" };
    var chips = Array.prototype.slice.call(scope.querySelectorAll("[data-lv-chip]"));
    Array.prototype.forEach.call(chips, function (chip) {
      chip.addEventListener("click", function () {
        var type = chip.getAttribute("data-lv-chip");
        Array.prototype.forEach.call(chips, function (c) {
          if (c.getAttribute("data-lv-chip") === type) c.classList.remove("is-on");
        });
        chip.classList.add("is-on");
        state[type] = chip.getAttribute("data-lv-val");
        apply();
      });
    });
    function apply() {
      var shown = 0;
      items.forEach(function (it) {
        var ok = true;
        if (state.q && (it.getAttribute("data-search") || "").indexOf(state.q) === -1) ok = false;
        if (ok && state.region !== "all" && it.getAttribute("data-region") !== state.region) ok = false;
        if (ok && state.kind !== "all" && it.getAttribute("data-kind") !== state.kind) ok = false;
        if (ok && state.status !== "all" && it.getAttribute("data-status") !== state.status) ok = false;
        it.hidden = !ok;
        if (ok) shown++;
      });
      if (countEl) countEl.textContent = "표시 " + comma(shown) + " / 전체 " + comma(items.length) + "건";
      if (emptyEl) emptyEl.hidden = shown !== 0;
    }
    if (qEl) qEl.addEventListener("input", function () { state.q = qEl.value.trim().toLowerCase(); apply(); });
    if (regionEl) regionEl.addEventListener("change", function () { state.region = regionEl.value; apply(); });
  });

  // ── 3. 표·시·군 블록 검색 ([data-lv-table])
  Array.prototype.forEach.call(document.querySelectorAll("[data-lv-table]"), function (bar) {
    var scope = bar.closest("section") || document;
    var rows = Array.prototype.slice.call(scope.querySelectorAll("[data-lv-row]"));
    if (!rows.length) return;
    var qEl = bar.querySelector('[data-lv="q"]');
    var countEl = scope.querySelector("[data-lv-count]");
    if (!qEl) return;
    qEl.addEventListener("input", function () {
      var q = qEl.value.trim().toLowerCase();
      var shown = 0;
      rows.forEach(function (r) {
        var ok = !q || (r.getAttribute("data-search") || "").indexOf(q) !== -1;
        r.hidden = !ok;
        if (ok) shown++;
      });
      if (countEl) countEl.textContent = comma(shown) + "개 표시";
    });
  });

  // ── 4. 비교표 열 정렬
  var cmp = document.getElementById("compare-table");
  if (cmp) {
    var ths = cmp.querySelectorAll("th[data-sort]");
    Array.prototype.forEach.call(ths, function (th, idx) {
      th.classList.add("lv-sortable");
      th.addEventListener("click", function () {
        var tbody = cmp.tBodies[0];
        var rows = Array.prototype.slice.call(tbody.rows);
        var mode = th.getAttribute("data-sort");
        var cur = th.getAttribute("data-dir") === "desc" ? "desc" : "asc";
        var dir = th.getAttribute("data-dir") === "asc" ? "desc" : "asc";
        Array.prototype.forEach.call(ths, function (t) {
          t.removeAttribute("data-dir");
          t.setAttribute("aria-sort", "none");
        });
        th.setAttribute("data-dir", dir);
        th.setAttribute("aria-sort", dir === "asc" ? "ascending" : "descending");
        rows.sort(function (a, b) {
          var ca = a.cells[idx], cb = b.cells[idx];
          if (mode === "num") {
            var va = Number(ca.getAttribute("data-v") || -1), vb = Number(cb.getAttribute("data-v") || -1);
            return dir === "asc" ? va - vb : vb - va;
          }
          var ta = (ca.textContent || "").trim(), tb = (cb.textContent || "").trim();
          return dir === "asc" ? ta.localeCompare(tb, "ko") : tb.localeCompare(ta, "ko");
        });
        rows.forEach(function (r) { tbody.appendChild(r); });
      });
    });
  }

  // ── 5. 나라장터 입찰공고 검색 (/bids/)
  var bidsList = document.getElementById("bids-list");
  if (bidsList) {
    (function () {
      var qEl = document.getElementById("bids-q");
      var sortEl = document.getElementById("bids-sort");
      var hideEl = document.getElementById("bids-hide-closed");
      var countEl = document.getElementById("bids-count");
      var emptyEl = document.getElementById("bids-empty");
      var chipEls = Array.prototype.slice.call(document.querySelectorAll("[data-bids-kind]"));
      var data = [];
      var state = { q: "", kind: "all" };
      var now = new Date();
      function kindCls(k) { return { "용역": "servc", "물품": "thng", "공사": "cnstwk" }[k] || ""; }
      function closeInfo(c) {
        if (!c) return { txt: "마감일 미상", expired: false };
        var d = new Date(c.replace(" ", "T"));
        if (isNaN(d.getTime())) return { txt: c, expired: false };
        var diff = Math.ceil((d - now) / 86400000);
        if (d < now) return { txt: c.slice(5, 16) + " 마감", expired: true };
        return { txt: c.slice(5, 16) + " (D-" + diff + ")", expired: false };
      }
      function card(x) {
        var ci = closeInfo(x.close);
        var price = x.price ? fmtWon(x.price) + "원" : "";
        var budget = x.budget ? ' <span class="muted">(예산 ' + esc(fmtWon(x.budget)) + "원)</span>" : "";
        return '<article class="pd-card lv-bid" data-kind="' + esc(x.kind) + '">' +
          '<div class="pd-card__head"><div class="pd-badges"><span class="badge lv-badge lv-badge--' + kindCls(x.kind) + '">' + esc(x.kind) + "</span>" +
          (x.ntceKind && x.ntceKind !== "등록공고" ? '<span class="badge lv-badge--대체">' + esc(x.ntceKind) + "</span>" : "") +
          '</div><span class="mono muted lv-bid__close">' + esc(ci.txt) + "</span></div>" +
          '<h3 class="lv-card__title">' + esc(x.title) + "</h3>" +
          '<dl class="pd-dl"><div><dt>기관</dt><dd>' + esc(x.inst) + (x.dmin && x.dmin !== x.inst ? " / " + esc(x.dmin) : "") + "</dd></div>" +
          '<div><dt>공고</dt><dd class="mono">' + esc((x.posted || "").slice(0, 16)) + "</dd></div>" +
          (price ? '<div><dt>추정가격</dt><dd class="mono">' + esc(price) + budget + "</dd></div>" : "") +
          (x.method || x.contract ? '<div><dt>방식</dt><dd>' + esc(x.method || "-") + (x.contract ? " · " + esc(x.contract) : "") + "</dd></div>" : "") +
          "</dl>" +
          '<div class="pd-card__foot">' + (x.url ? '<a class="pd-ext" href="' + esc(x.url) + '" target="_blank" rel="noopener">나라장터 공고 원문 ↗</a>' : "") +
          '<span class="pd-basis muted mono">' + esc(x.no) + "</span></div></article>";
      }
      function apply() {
        var hideClosed = hideEl ? hideEl.checked : true;
        var rows = data.filter(function (x) { return (x.ntceKind || "").indexOf("취소") === -1; });
        rows = rows.filter(function (x) {
          if (state.kind !== "all" && x.kind !== state.kind) return false;
          if (hideClosed && closeInfo(x.close).expired) return false;
          if (state.q) {
            var blob = (x.title + " " + x.inst + " " + x.dmin + " " + x.no + " " + (x.method || "")).toLowerCase();
            if (blob.indexOf(state.q) === -1) return false;
          }
          return true;
        });
        var sort = sortEl ? sortEl.value : "posted";
        rows.sort(function (a, b) {
          if (sort === "close") {
            var ca = a.close || "9999", cb = b.close || "9999";
            return ca < cb ? -1 : ca > cb ? 1 : 0;
          }
          if (sort === "price") return (Number(b.price) || 0) - (Number(a.price) || 0);
          return (b.posted || "").localeCompare(a.posted || "");
        });
        var cap = 200;
        bidsList.innerHTML = rows.slice(0, cap).map(card).join("");
        if (countEl) countEl.textContent = comma(rows.length) + "건" + (rows.length > cap ? " 중 상위 " + cap + "건 표시" : " 표시");
        if (emptyEl) emptyEl.hidden = rows.length !== 0;
      }
      Array.prototype.forEach.call(chipEls, function (chip) {
        chip.addEventListener("click", function () {
          chipEls.forEach(function (c) { c.classList.remove("is-on"); });
          chip.classList.add("is-on");
          state.kind = chip.getAttribute("data-bids-kind");
          apply();
        });
      });
      if (qEl) qEl.addEventListener("input", function () { state.q = qEl.value.trim().toLowerCase(); apply(); });
      if (sortEl) sortEl.addEventListener("change", apply);
      if (hideEl) hideEl.addEventListener("change", apply);
      fetch("../data/live/bids.json").then(function (r) { return r.json(); }).then(function (d) {
        data = d.items || [];
        apply();
      }).catch(function () {
        if (countEl) countEl.textContent = "전체 목록을 불러오지 못했습니다. 최신 공고는 아래 목록에 있습니다.";
      });
    })();
  }

  // ── 6. 서울 지하철 혼잡도 (/subway/)
  var subEl = document.getElementById("subway-data");
  if (subEl) {
    (function () {
      var data = JSON.parse(subEl.textContent || "{}");
      var stations = data.stations || [], slots = data.slots || [];
      var qEl = document.getElementById("sub-q");
      var selEl = document.getElementById("sub-station");
      var outEl = document.getElementById("sub-out");
      var cntEl = document.getElementById("sub-count");
      var names = [];
      var seen = {};
      stations.forEach(function (s) { if (!seen[s.name]) { seen[s.name] = 1; names.push(s.name); } });
      names.sort(function (a, b) { return a.localeCompare(b, "ko"); });
      function heat(v) {
        if (v == null) return "";
        if (v >= 130) return " lv-heat--4";
        if (v >= 100) return " lv-heat--3";
        if (v >= 70) return " lv-heat--2";
        if (v >= 40) return " lv-heat--1";
        return "";
      }
      function render(name) {
        var list = stations.filter(function (s) { return s.name === name; });
        if (!list.length) {
          outEl.innerHTML = '<p class="pd-empty">"' + esc(name) + '" 역을 찾을 수 없습니다. 역 이름을 정확히 입력하거나 목록에서 골라 주세요.</p>';
          return;
        }
        var html = list.map(function (st) {
          var days = st.dirs || {};
          var rows = slots.map(function (sl, i) {
            var a = (days["평일"] || [])[i], b = (days["토요일"] || [])[i], c = (days["일요일"] || [])[i];
            return "<tr><th scope=\"row\" class=\"mono\">" + esc(sl) + "</th>" +
              '<td class="num mono' + heat(a) + '">' + (a == null ? "-" : a + "%") + "</td>" +
              '<td class="num mono' + heat(b) + '">' + (b == null ? "-" : b + "%") + "</td>" +
              '<td class="num mono' + heat(c) + '">' + (c == null ? "-" : c + "%") + "</td></tr>";
          }).join("");
          return '<div class="lv-sub-block"><h3 class="h3">' + esc(st.line) + " " + esc(st.name) +
            (st.dir ? ' <span class="muted mono lv-small">' + esc(st.dir) + "</span>" : "") + "</h3>" +
            '<div class="table-wrap lv-tscroll"><table class="cat-table pd-table pd-table--narrow lv-sub-table"><thead><tr>' +
            '<th scope="col">시간대</th><th scope="col">평일</th><th scope="col">토요일</th><th scope="col">일요일</th></tr></thead>' +
            "<tbody>" + rows + "</tbody></table></div></div>";
        }).join("");
        outEl.innerHTML = html;
      }
      function onPick(v) {
        var name = (v || "").trim();
        if (!name) return;
        var exact = stations.some(function (s) { return s.name === name; });
        if (!exact) {
          var cand = names.filter(function (n) { return n.indexOf(name) !== -1; });
          if (cand.length === 1) name = cand[0];
          else if (cand.length > 1) {
            outEl.innerHTML = '<p class="pd-note">비슷한 역이 여러 개입니다: ' + cand.slice(0, 12).map(esc).join(", ") + '... 목록에서 골라 주세요.</p>';
            return;
          }
        }
        if (selEl && selEl.value !== name) selEl.value = name;
        render(name);
      }
      if (selEl) selEl.addEventListener("change", function () { onPick(selEl.value); });
      if (qEl) {
        qEl.addEventListener("change", function () { onPick(qEl.value); });
        qEl.addEventListener("keydown", function (e) { if (e.key === "Enter") { e.preventDefault(); onPick(qEl.value); } });
      }
      // 주소 해시(#역명)로 바로 열기
      function fromHash() {
        var h = decodeURIComponent((location.hash || "").replace(/^#/, ""));
        if (h && seen[h]) { if (qEl) qEl.value = h; if (selEl) selEl.value = h; render(h); }
      }
      window.addEventListener("hashchange", fromHash);
      fromHash();
    })();
  }
})();
