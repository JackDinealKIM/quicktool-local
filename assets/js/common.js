(function () {
  // 허브 검색 폼: 고른 시의 지도 페이지로 이동
  var form = document.querySelector("form[data-city-pick]");
  if (form) {
    var sel = form.querySelector("select[name='__city']");
    var q = form.querySelector("input[name='q']");
    if (sel) {
      var go = function (e) {
        if (e) e.preventDefault();
        var city = sel.value || "guri";
        var val = (q && q.value ? q.value.trim() : "");
        var url = city + "/gift-card/" + (val ? "?q=" + encodeURIComponent(val) : "");
        window.location.href = url;
      };
      form.addEventListener("submit", go);
    }
  }

  // 홈 「내 단골」 모아보기 (localStorage, 지도 페이지의 ☆ 단골 저장과 같은 키)
  var box = document.getElementById("fav-home");
  if (!box) return;
  var countEl = document.getElementById("fav-home-count");
  var FAV_KEY = "qlocal.favs.v1";
  var CITIES = {
    guri: { name: "구리", currency: "구리사랑카드" }, namyangju: { name: "남양주", currency: "남양주사랑상품권" },
    hanam: { name: "하남", currency: "하머니" }, suwon: { name: "수원", currency: "수원페이" },
    yongin: { name: "용인", currency: "용인와이페이" }, seongnam: { name: "성남", currency: "성남사랑상품권" },
    bucheon: { name: "부천", currency: "부천페이" }, ansan: { name: "안산", currency: "안산화폐 다온" },
    hwaseong: { name: "화성", currency: "희망화성지역화폐" }, anyang: { name: "안양", currency: "안양사랑상품권" },
    pyeongtaek: { name: "평택", currency: "평택사랑상품권" }, siheung: { name: "시흥", currency: "시흥화폐 시루" },
    gimpo: { name: "김포", currency: "김포페이" }, gwangmyeong: { name: "광명", currency: "광명사랑화폐" },
    gwangju: { name: "광주", currency: "광주사랑카드" }, gunpo: { name: "군포", currency: "군포애머니" },
    icheon: { name: "이천", currency: "이천사랑지역화폐" }, osan: { name: "오산", currency: "오산화폐 오색전" },
    anseong: { name: "안성", currency: "안성사랑카드" }, uiwang: { name: "의왕", currency: "의왕사랑상품권" },
    yeoju: { name: "여주", currency: "여주사랑카드" }, yangpyeong: { name: "양평", currency: "양평통보" },
    gwacheon: { name: "과천", currency: "과천화폐 과천토리" }, goyang: { name: "고양", currency: "고양페이" },
    uijeongbu: { name: "의정부", currency: "의정부사랑카드" }, paju: { name: "파주", currency: "파주페이" },
    yangju: { name: "양주", currency: "양주사랑카드" }, pocheon: { name: "포천", currency: "포천사랑상품권" },
    dongducheon: { name: "동두천", currency: "동두천사랑카드" }, gapyeong: { name: "가평", currency: "가평GP페이" },
    yeoncheon: { name: "연천", currency: "연천사랑상품권" }
  };
  var ORDER = ["guri", "namyangju", "hanam", "suwon", "yongin", "seongnam", "bucheon", "ansan", "hwaseong",
    "anyang", "pyeongtaek", "siheung", "gimpo", "gwangmyeong", "gwangju", "gunpo", "icheon", "osan", "anseong",
    "uiwang", "yeoju", "yangpyeong", "gwacheon", "goyang", "uijeongbu", "paju", "yangju", "pocheon",
    "dongducheon", "gapyeong", "yeoncheon"];

  function readFavs() {
    try {
      var raw = window.localStorage.getItem(FAV_KEY);
      var arr = raw ? JSON.parse(raw) : [];
      return Array.isArray(arr) ? arr : [];
    } catch (e) {
      return null;
    }
  }

  function saveFavs(arr) {
    try {
      window.localStorage.setItem(FAV_KEY, JSON.stringify(arr));
      return true;
    } catch (e) {
      return false;
    }
  }

  function setCount(n) {
    if (countEl) countEl.textContent = "(" + n + ")";
  }

  function emptyBox(message) {
    box.textContent = "";
    var panel = document.createElement("div");
    panel.className = "panel";
    var p = document.createElement("p");
    p.className = "body-p";
    if (message) {
      p.textContent = message;
    } else {
      p.appendChild(document.createTextNode("아직 저장한 단골이 없습니다. "));
      var a = document.createElement("a");
      a.href = "regions/";
      a.textContent = "전체 지역 허브";
      p.appendChild(a);
      p.appendChild(document.createTextNode("에서 가맹점 지도를 골라 가게 오른쪽의 ☆를 누르면 이곳에 모여요."));
    }
    panel.appendChild(p);
    box.appendChild(panel);
  }

  function render() {
    var favs = readFavs();
    if (favs === null) {
      setCount(0);
      emptyBox("이 브라우저에서는 단골 저장을 쓸 수 없어요. 저장 공간이 막혀 있는지 확인해 주세요.");
      return;
    }
    setCount(favs.length);
    if (!favs.length) {
      emptyBox(null);
      return;
    }
    box.textContent = "";
    var order = ORDER;
    var groups = {};
    favs.forEach(function (f) {
      if (!f || !f.name) return;
      var c = f.city || "";
      if (!groups[c]) groups[c] = [];
      groups[c].push(f);
    });
    order.forEach(function (city) {
      if (!groups[city]) return;
      var list = groups[city];
      var info = CITIES[city] || { name: city, currency: "" };
      var panel = document.createElement("div");
      panel.className = "panel fav-group";
      var h = document.createElement("h3");
      h.textContent = info.name + " 단골 ";
      var cnt = document.createElement("span");
      cnt.className = "muted mono";
      cnt.textContent = list.length + "곳";
      h.appendChild(cnt);
      panel.appendChild(h);
      var ul = document.createElement("ul");
      ul.className = "fav-list";
      list.forEach(function (f) {
        var li = document.createElement("li");
        var infoDiv = document.createElement("div");
        infoDiv.className = "fav-item";
        var b = document.createElement("b");
        b.textContent = f.name;
        infoDiv.appendChild(b);
        if (f.dong) {
          var badge = document.createElement("span");
          badge.className = "badge";
          badge.textContent = f.dong;
          infoDiv.appendChild(badge);
        }
        if (f.catLabel) {
          var catBadge = document.createElement("span");
          catBadge.className = "badge";
          catBadge.textContent = f.catLabel;
          infoDiv.appendChild(catBadge);
        }
        var addr = document.createElement("span");
        addr.className = "store-addr";
        addr.textContent = f.addr || "";
        infoDiv.appendChild(addr);
        li.appendChild(infoDiv);

        var actions = document.createElement("div");
        actions.className = "fav-actions";
        var mapLink = document.createElement("a");
        mapLink.className = "sec__more";
        mapLink.href = (f.city || "guri") + "/gift-card/?q=" + encodeURIComponent(f.name);
        mapLink.textContent = "지도에서 보기 →";
        actions.appendChild(mapLink);
        var remove = document.createElement("button");
        remove.type = "button";
        remove.className = "btn btn--ghost fav-remove";
        remove.textContent = "단골 해제";
        remove.setAttribute("aria-label", f.name + " 단골 해제");
        remove.addEventListener("click", function () {
          var cur = readFavs() || [];
          var next = cur.filter(function (x) { return x.key !== f.key; });
          if (saveFavs(next)) render();
        });
        actions.appendChild(remove);
        li.appendChild(actions);
        ul.appendChild(li);
      });
      panel.appendChild(ul);
      box.appendChild(panel);
    });
  }

  render();
})();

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
