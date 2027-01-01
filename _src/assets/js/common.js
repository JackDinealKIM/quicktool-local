// 퀵툴즈 로컬 공통 스크립트 — 링크 공유, 상단 지역 드롭다운 닫기.
// (2027-01-01 가맹점 디렉터리 제거와 함께 허브 검색 폼 이동·단골 즐겨찾기 코드를 걷어냈다.)
(function () {
  "use strict";

  // ── 링크 공유: navigator.share 있으면 네이티브 공유창, 없으면 클립보드 복사 + 토스트
  var toastTimer = null;
  function getToast() {
    var el = document.getElementById("ql-toast");
    if (!el) {
      el = document.createElement("div");
      el.id = "ql-toast";
      el.className = "ql-toast";
      el.setAttribute("role", "status");
      el.setAttribute("aria-live", "polite");
      document.body.appendChild(el);
    }
    return el;
  }
  function showToast(msg) {
    var el = getToast();
    el.textContent = msg;
    el.classList.add("is-show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.classList.remove("is-show"); }, 2600);
  }
  function copyText(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(text).then(function () { return true; }, function () { return fallbackCopy(text); });
    }
    return Promise.resolve(fallbackCopy(text));
  }
  function fallbackCopy(text) {
    try {
      var ta = document.createElement("textarea");
      ta.value = text;
      ta.setAttribute("readonly", "");
      ta.style.position = "fixed";
      ta.style.left = "-9999px";
      document.body.appendChild(ta);
      ta.select();
      var ok = document.execCommand("copy");
      document.body.removeChild(ta);
      return ok;
    } catch (e) { return false; }
  }
  window.qlCopyText = copyText;
  window.qlToast = showToast;
  window.qlShare = function (url, title) {
    if (!url) return;
    if (navigator.share) {
      navigator.share({ title: title || document.title, text: title || "", url: url }).catch(function (err) {
        if (err && err.name === "AbortError") return;
        copyText(url).then(function (ok) {
          showToast(ok ? "링크가 복사됐어요" : "링크를 복사하지 못했어요. 주소창의 주소를 복사해 주세요.");
        });
      });
      return;
    }
    copyText(url).then(function (ok) {
      showToast(ok ? "링크가 복사됐어요" : "링크를 복사하지 못했어요. 주소창의 주소를 복사해 주세요.");
    });
  };

  // 정적 [공유] 버튼 (소식 카드·상세 페이지)
  document.addEventListener("click", function (e) {
    var btn = e.target.closest ? e.target.closest(".share-btn[data-share-url]") : null;
    if (!btn) return;
    e.preventDefault();
    window.qlShare(btn.getAttribute("data-share-url"), btn.getAttribute("data-share-title") || "");
  });

  // ── 상단 지역 드롭다운: 바깥 클릭·Esc로 닫기
  var dds = document.querySelectorAll(".nav-dd");
  Array.prototype.forEach.call(dds, function (dd) {
    document.addEventListener("click", function (e) {
      if (dd.open && !dd.contains(e.target)) dd.open = false;
    });
    dd.addEventListener("keydown", function (e) {
      if (e.key === "Escape") { dd.open = false; var sm = dd.querySelector("summary"); if (sm) sm.focus(); }
    });
  });

  // ── 전체 지역 허브(/regions/) 검색 필터
  var q = document.getElementById("region-q");
  if (q) {
    var cards = document.querySelectorAll(".region-card");
    var blocks = document.querySelectorAll(".region-block");
    var countEl = document.getElementById("region-count");
    var emptyEl = document.getElementById("region-empty");
    var total = cards.length;
    var filter = function () {
      var tokens = (q.value || "").trim().toLowerCase().split(/\s+/).filter(Boolean);
      var shown = 0;
      Array.prototype.forEach.call(cards, function (card) {
        var hay = (card.getAttribute("data-search") || "").toLowerCase();
        var ok = tokens.every(function (t) { return hay.indexOf(t) !== -1; });
        card.classList.toggle("is-hidden", !ok);
        if (ok) shown++;
      });
      Array.prototype.forEach.call(blocks, function (b) {
        var any = b.querySelector(".region-card:not(.is-hidden)");
        b.classList.toggle("is-hidden", !any);
      });
      if (countEl) countEl.textContent = tokens.length ? ("검색 결과 " + shown + "개 시·군") : (total + "개 시·군 전체");
      if (emptyEl) emptyEl.hidden = shown !== 0;
    };
    q.addEventListener("input", filter);
    filter();
  }
})();
