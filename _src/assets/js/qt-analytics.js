/* 퀵툴즈 · 퀵툴즈 로컬 — GA4(G-DX16824PQH) 행동 이벤트 (2026-12-29)
 *
 * 수집 원칙
 *  - 입력값·검색어 원문·파일 이름·파일 내용·금액·좌표 같은 민감정보는 절대 보내지 않는다.
 *    · 검색은 "글자 수 구간"만, 버튼은 입력값이 아닌 버튼 종류·정제된 짧은 라벨만 보낸다.
 *    · 버튼 라벨에 숫자·경로·파일 확장자·@ 가 있으면 라벨을 버리고 버튼 id 또는 action_type 만 보낸다.
 *  - 광고 차단기로 gtag.js가 막혀 있거나 window.gtag가 없어도 오류 없이 조용히 동작한다.
 *  - 이벤트 이름
 *      본체(quicktool.kr) : tool_view, tool_action, funnel_nav, search_use, outbound_click
 *      로컬(/local/)     : local_region_click, local_category_click, local_news_click,
 *                          local_filter_use, local_nav_click, search_use, outbound_click
 */
(function () {
  "use strict";

  // 도구 번호 → 카테고리 slug (data-qt-cat 이 없을 때의 폴백)
  var CAT_OF = {
    "01": "image-pdf", "02": "image-pdf", "03": "image-pdf", "04": "life-docs",
    "05": "salary", "06": "tax", "07": "salary", "08": "realestate",
    "09": "life-docs", "10": "life-docs", "11": "life-docs", "12": "life-docs",
    "13": "realestate", "14": "image-pdf", "15": "life-docs", "16": "realestate",
    "17": "life-docs", "18": "tax", "19": "salary", "20": "tax",
    "21": "asset-tax", "22": "tax", "23": "tax", "24": "tax",
    "25": "asset-tax", "26": "asset-tax", "27": "asset-tax", "28": "asset-tax",
    "29": "salary", "30": "salary", "31": "tax", "32": "realestate",
    "33": "salary", "34": "realestate", "35": "life-docs", "36": "life-docs",
    "37": "life-docs", "38": "realestate", "39": "life-docs", "40": "life-docs",
    "41": "life-docs", "42": "tax", "43": "image-pdf", "44": "asset-tax",
    "45": "salary"
  };

  // 경기도 31개 시·군 slug (로컬 페이지 분류용)
  var CITIES = {
    guri: 1, namyangju: 1, hanam: 1, suwon: 1, yongin: 1, seongnam: 1, bucheon: 1,
    ansan: 1, hwaseong: 1, anyang: 1, pyeongtaek: 1, siheung: 1, gimpo: 1,
    gwangmyeong: 1, gwangju: 1, gunpo: 1, icheon: 1, osan: 1, anseong: 1, uiwang: 1,
    yeoju: 1, yangpyeong: 1, gwacheon: 1, goyang: 1, uijeongbu: 1, paju: 1,
    yangju: 1, pocheon: 1, dongducheon: 1, gapyeong: 1, yeoncheon: 1
  };

  function send(name, params) {
    if (typeof window.gtag !== "function") return;
    try { window.gtag("event", name, params || {}); } catch (e) { /* noop */ }
  }

  function onReady(fn) {
    if (document.readyState === "loading") {
      document.addEventListener("DOMContentLoaded", fn, { once: true });
    } else {
      fn();
    }
  }

  function closest(el, sel) {
    if (!el || el.nodeType !== 1) return null;
    try { return el.closest(sel); } catch (e) { return null; }
  }

  function attrOf(el, name) {
    return el && el.getAttribute ? (el.getAttribute(name) || "") : "";
  }

  function scriptEl() {
    if (document.currentScript && document.currentScript.src) return document.currentScript;
    var ss = document.getElementsByTagName("script");
    for (var i = ss.length - 1; i >= 0; i--) {
      if ((ss[i].getAttribute("src") || "").indexOf("qt-analytics.js") !== -1) return ss[i];
    }
    return null;
  }

  var SELF = scriptEl();
  var PATH = location.pathname || "/";
  var SURFACE = attrOf(SELF, "data-qt-surface");
  if (SURFACE !== "local" && SURFACE !== "main") {
    SURFACE = /\/local(\/|$)/.test(PATH) ? "local" : "main";
  }

  // ── 공통: 링크 해석 (query·hash 는 보내지 않는다) ─────────────────────────────
  function linkTarget(a) {
    var raw = a.getAttribute("href") || "";
    if (!raw || raw.charAt(0) === "#") return null;
    if (/^(mailto:|tel:|javascript:|data:)/i.test(raw)) return null;
    var u;
    try { u = new URL(raw, location.href); } catch (e) { return null; }
    if (u.protocol !== "http:" && u.protocol !== "https:") return null;
    return u;
  }

  function isOutbound(u) {
    return u.hostname && u.hostname !== location.hostname;
  }

  // ── 본체(quicktool.kr) ────────────────────────────────────────────────────────
  function initMain() {
    var toolNo = attrOf(SELF, "data-qt-tool");
    var toolCat = attrOf(SELF, "data-qt-cat");
    var m = PATH.match(/^\/(\d{2})-[a-z0-9-]+/);
    if (!toolNo && m) toolNo = m[1];
    if (toolNo && !toolCat) toolCat = CAT_OF[toolNo] || "";

    if (toolNo) {
      onReady(function () {
        send("tool_view", { tool_no: toolNo, category: toolCat || "unknown" });
      });
    }

    function mainSection(el) {
      if (closest(el, ".catnav")) return "catnav";
      if (closest(el, ".funnel")) return "funnel";
      if (closest(el, 'section[aria-labelledby="rel-h"]')) return "related";
      if (closest(el, ".xnext")) return "xnext";
      if (closest(el, "#qresults")) return "search_result";
      if (closest(el, ".catgrid")) return "category_card";
      if (closest(el, ".cards")) return "category_hub";
      if (closest(el, ".catnext__grid")) return "catnext";
      if (closest(el, ".cl-list, .cl-panel")) return "checklist";
      if (closest(el, ".breadcrumb")) return "breadcrumb";
      if (closest(el, "header.bar")) return "header";
      if (closest(el, "footer.foot")) return "footer";
      return "";
    }

    // 버튼 클릭 → 행동 종류 분류
    function classifyAction(el) {
      var id = (el.id || "").toLowerCase();
      var txt = ((el.textContent || "") + " " + (el.getAttribute("aria-label") || "")).replace(/\s+/g, " ").trim();
      var t = txt.toLowerCase();
      var cls = typeof el.className === "string" ? el.className.toLowerCase() : "";
      if (el.hasAttribute("data-preset") || /(^|[^a-z])preset([^a-z]|$)/.test(cls) || txt.indexOf("프리셋") !== -1) return "preset";
      if (id.indexOf("zip") !== -1 || /(^|[^a-z])zip([^a-z]|$)/.test(t)) return "zip";
      if (id.indexOf("copy") !== -1 || txt.indexOf("복사") !== -1) return "copy";
      if (id.indexOf("share") !== -1 || txt.indexOf("공유") !== -1) return "share";
      if (/(^|[-_])(demo|sample)([-_]|$)/.test(id) || txt.indexOf("예시") !== -1 || txt.indexOf("샘플") !== -1) return "sample";
      if (/(reset|clear|discard|undo)/.test(id) || /초기화|리셋|비우기|지우기|되돌리기/.test(txt)) return "reset";
      if (/(download|save-btn)/.test(id) || /(^|[-_])dl(?:[-_]|$)/.test(id) ||
          /다운로드|내려받기|받기\s*↓|저장\s*↓|json\s*백업|\.md|\.txt|\.csv/.test(t)) return "download";
      if (/(run|convert|make|apply|calc|btn-j-|btn-w-|save|backup|export)/.test(id) ||
          /계산|변환|합치기|분할|추출|만들기|생성|실행|압축|적용|반영/.test(txt)) return "calculate";
      return "";
    }

    // 라벨 정제: 숫자·경로·확장자·@ 가 있으면 원문 라벨을 쓰지 않는다(파일명·금액 유출 방지)
    function safeLabel(el, actionType) {
      var raw = (el.getAttribute("aria-label") || el.textContent || "").replace(/\s+/g, " ").trim();
      var risky = /[0-9@\/\\]/.test(raw) ||
        /\.(?:jpe?g|png|webp|gif|bmp|svg|pdf|txt|csv|json|md|zip|docx?|xlsx?|pptx?|hwp|hwpx)\b/i.test(raw) ||
        raw.length > 30;
      if (!risky) {
        var clean = raw.replace(/[^가-힣a-zA-Z()\s]/g, " ").replace(/\s+/g, " ").trim();
        if (clean && clean.length <= 24) return clean;
      }
      var id = (el.id || "").replace(/[^a-zA-Z0-9_-]/g, "").slice(0, 32);
      return id || actionType;
    }

    document.addEventListener("click", function (e) {
      var t = e.target;
      if (!t || t.nodeType !== 1) return;

      var a = closest(t, "a[href]");
      if (a) {
        var u = linkTarget(a);
        if (!u) return;
        if (isOutbound(u)) {
          send("outbound_click", { host: u.hostname, surface: "main" });
          return;
        }
        var sec = mainSection(a);
        if (sec) {
          send("funnel_nav", { section: sec, target_path: u.pathname, from_path: PATH });
        }
        return;
      }

      if (!toolNo) return;
      var btn = closest(t, "button, [role='button'], a[download]");
      if (!btn) return;
      var type = classifyAction(btn);
      if (!type) return;
      send("tool_action", { action_type: type, tool_no: toolNo, label: safeLabel(btn, type) });
    }, true);

    // 검색: 검색어 원문은 보내지 않고 글자 수 구간 + 결과 유무만 (디바운스 600ms)
    var searchTimer = null;
    document.addEventListener("input", function (e) {
      var el = e.target;
      if (!el || el.id !== "qsearch-input") return;
      if (searchTimer) clearTimeout(searchTimer);
      var v = (el.value || "").trim();
      if (v.length < 2) return;
      var lenBucket = v.length >= 7 ? "7+" : (v.length >= 4 ? "4-6" : "2-3");
      searchTimer = setTimeout(function () {
        var scope = (document.body && document.body.getAttribute("data-qt-scope")) || "all";
        var res = document.getElementById("qresults");
        var rows = document.querySelectorAll("#qresults-list .qrow").length;
        var has = 0;
        if (res && !res.hidden) has = rows > 0 ? 1 : 0;
        send("search_use", { surface: "main", scope: scope, query_len: lenBucket, has_results: has });
      }, 600);
    });
  }

  // ── 로컬(/local/) ────────────────────────────────────────────────────────────
  function initLocal() {
    function localSegs(path) {
      var i = path.indexOf("/local/");
      var rel = i !== -1 ? path.slice(i + 7) : path.replace(/^\/+/, "");
      return rel.split("/").filter(function (x) { return !!x; });
    }

    var CUR_SEGS = localSegs(PATH);
    var PAGE_KEY = CUR_SEGS.join("/") || "home";

    function localInfo(u) {
      var segs = localSegs(u.pathname);
      var city = (segs[0] && CITIES[segs[0]]) ? segs[0] : "";
      var category = "";
      if (city && segs[1] === "gift-card" && segs[2] && segs[2] !== "index.html") category = segs[2];
      var newsId = "";
      var newsCity = "";
      for (var i = 0; i < segs.length; i++) {
        if (segs[i] === "news" && segs[i + 1] && segs[i + 1] !== "index.html") {
          newsId = segs[i + 1];
          newsCity = i > 0 ? segs[i - 1] : "";
          break;
        }
      }
      return { city: city, category: category, newsId: newsId, newsCity: newsCity };
    }

    function localSection(el) {
      if (closest(el, ".nav")) return "nav";
      if (closest(el, "header.bar")) return "header";
      if (closest(el, "footer.foot")) return "footer";
      if (closest(el, ".news-card")) return "news_card";
      if (closest(el, ".cat-card")) return "category_card";
      if (closest(el, ".city-card")) return "city_card";
      if (closest(el, ".region-tile")) return "region_tile";
      if (closest(el, ".tile")) return "tile";
      if (closest(el, ".lv-filterbar, .pd-tools")) return "filter";
      if (closest(el, ".crumb")) return "crumb";
      if (closest(el, "main")) return "content";
      return "other";
    }

    document.addEventListener("click", function (e) {
      var t = e.target;
      if (!t || t.nodeType !== 1) return;

      // 1) 공공데이터 허브·생활정보 필터 (칩·탭·정렬)
      var fc = closest(t, "[data-lv-chip], [data-lv-tab], [data-pd-f], [data-pd-tf], [data-bids-kind], th[data-sort]");
      if (fc) {
        var filter = "chip", value = "";
        if (fc.hasAttribute("data-lv-chip")) {
          filter = fc.getAttribute("data-lv-chip") || "chip";
          value = fc.getAttribute("data-lv-val") || "";
        } else if (fc.hasAttribute("data-lv-tab")) {
          filter = "tab";
          value = fc.getAttribute("data-lv-tab") || "";
        } else if (fc.hasAttribute("data-pd-f")) {
          filter = "pd_chip";
          value = fc.getAttribute("data-pd-f") || "all";
        } else if (fc.hasAttribute("data-pd-tf")) {
          filter = "pd_table";
          value = fc.getAttribute("data-pd-tf") || "all";
        } else if (fc.hasAttribute("data-bids-kind")) {
          filter = "bids_kind";
          value = fc.getAttribute("data-bids-kind") || "all";
        } else if (fc.hasAttribute("data-sort")) {
          filter = "sort";
          value = fc.getAttribute("data-sort") || "";
        }
        send("local_filter_use", { page: PAGE_KEY, filter: filter, value: String(value).slice(0, 40) });
        return;
      }

      // 2) 링크 클릭
      var a = closest(t, "a[href]");
      if (!a) return;
      var u = linkTarget(a);
      if (!u) return;
      if (isOutbound(u)) {
        send("outbound_click", { host: u.hostname, surface: "local" });
        return;
      }
      var info = localInfo(u);
      var sec = localSection(a);
      if (info.newsId) {
        send("local_news_click", {
          city: info.newsCity || "", news_id: info.newsId, section: sec,
          target_path: u.pathname, from_path: PATH
        });
        return;
      }
      if (info.city && info.category) {
        send("local_category_click", {
          city: info.city, category: info.category, section: sec,
          target_path: u.pathname, from_path: PATH
        });
        return;
      }
      if (info.city) {
        send("local_region_click", {
          city: info.city, section: sec, target_path: u.pathname, from_path: PATH
        });
        return;
      }
      if (sec === "nav" || sec === "header" || sec === "footer" || sec === "crumb" || sec === "content") {
        send("local_nav_click", { section: sec, target_path: u.pathname, from_path: PATH });
      }
    }, true);

    // 3) 필터 select 변경
    document.addEventListener("change", function (e) {
      var el = e.target;
      if (!el || el.nodeType !== 1) return;
      if (el.matches && el.matches("select[data-lv], select.lv-select, #bids-sort")) {
        var filter = el.getAttribute("data-lv") || el.id || "select";
        send("local_filter_use", { page: PAGE_KEY, filter: filter, value: String(el.value || "").slice(0, 40) });
      }
    });

    // 4) 검색: 검색어 원문 없이 글자 수 구간만 (디바운스 600ms)
    var searchTimer = null;
    document.addEventListener("input", function (e) {
      var el = e.target;
      if (!el || el.nodeType !== 1) return;
      var isSearch = (el.getAttribute && (el.getAttribute("data-lv") === "q" || el.hasAttribute("data-pd-q") ||
        el.hasAttribute("data-pd-tq") || el.getAttribute("name") === "q" || el.type === "search"));
      if (!isSearch) return;
      if (searchTimer) clearTimeout(searchTimer);
      var v = (el.value || "").trim();
      if (v.length < 2) return;
      var lenBucket = v.length >= 7 ? "7+" : (v.length >= 4 ? "4-6" : "2-3");
      searchTimer = setTimeout(function () {
        send("search_use", { surface: "local", page: PAGE_KEY, query_len: lenBucket });
      }, 600);
    });
  }

  if (SURFACE === "local") initLocal();
  else initMain();
})();
