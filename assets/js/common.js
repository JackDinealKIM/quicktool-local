(function () {
  // 허브 검색 폼: 고른 시의 지도 페이지로 이동
  var form = document.querySelector("form[data-city-pick]");
  if (!form) return;
  var sel = form.querySelector("select[name='__city']");
  var q = form.querySelector("input[name='q']");
  if (!sel) return;
  function go(e) {
    if (e) e.preventDefault();
    var city = sel.value || "guri";
    var val = (q && q.value ? q.value.trim() : "");
    var url = city + "/gift-card/" + (val ? "?q=" + encodeURIComponent(val) : "");
    window.location.href = url;
  }
  form.addEventListener("submit", go);
})();
