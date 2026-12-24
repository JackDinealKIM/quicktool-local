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
    guri: { name: "구리", currency: "구리사랑카드" },
    namyangju: { name: "남양주", currency: "남양주사랑상품권" },
    hanam: { name: "하남", currency: "하머니" }
  };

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
      var links = [["guri", "구리"], ["namyangju", "남양주"], ["hanam", "하남"]];
      links.forEach(function (x, i) {
        if (i) p.appendChild(document.createTextNode(", "));
        var a = document.createElement("a");
        a.href = x[0] + "/gift-card/";
        a.textContent = x[1] + " 가맹점 지도";
        p.appendChild(a);
      });
      p.appendChild(document.createTextNode("에서 가게 오른쪽의 ☆를 누르면 이곳에 모여요."));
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
    var order = ["guri", "namyangju", "hanam"];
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
