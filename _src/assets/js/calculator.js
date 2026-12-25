(function () {
  "use strict";
  var form = document.getElementById("calc-form");
  if (!form) return;
  var presets = Array.isArray(window.__CALC_PRESETS__) ? window.__CALC_PRESETS__ : [];
  var el = {
    preset: document.getElementById("calc-preset"),
    rate: document.getElementById("calc-rate"),
    limit: document.getElementById("calc-limit"),
    charge: document.getElementById("calc-charge"),
    share: document.getElementById("calc-share"),
    basis: document.getElementById("calc-preset-basis"),
    month: document.getElementById("calc-month"),
    year: document.getElementById("calc-year"),
    eff: document.getElementById("calc-eff"),
    note: document.getElementById("calc-note")
  };
  if (!el.preset || !el.rate || !el.limit || !el.charge || !el.share) return;

  function num(input) {
    var v = parseFloat(String(input.value || "").replace(/,/g, ""));
    return isFinite(v) && v >= 0 ? v : 0;
  }

  function fmtWon(n) {
    return Math.round(n).toLocaleString("ko-KR") + "원";
  }

  function presetBySlug(slug) {
    for (var i = 0; i < presets.length; i++) {
      if (presets[i].slug === slug) return presets[i];
    }
    return null;
  }

  function setBasis(p) {
    if (el.basis && p) el.basis.textContent = p.basis;
  }

  function calc() {
    var ratePct = Math.min(100, num(el.rate));
    var rate = ratePct / 100;
    var lim = num(el.limit);
    var ch = num(el.charge);
    var sharePct = Math.min(100, num(el.share));
    var share = sharePct / 100;

    var applied = Math.min(ch, lim);
    var incentive = applied * rate;
    var used = ch * share;
    var monthSave = incentive * share;
    var yearSave = monthSave * 12;
    var eff = used > 0 ? (monthSave / used * 100) : 0;

    el.month.textContent = fmtWon(monthSave);
    el.year.textContent = fmtWon(yearSave);
    el.eff.textContent = eff.toFixed(1) + "%";

    var notes = [];
    if (ch <= 0) {
      notes.push("월 충전액을 입력하면 절약액을 계산합니다.");
    } else if (lim <= 0) {
      notes.push("월 충전 한도가 0원이면 인센티브가 붙지 않습니다.");
    } else if (ch > lim) {
      notes.push("월 충전 한도(" + fmtWon(lim) + ")를 넘는 " + fmtWon(ch - lim) +
        "에는 인센티브가 붙지 않아요. 한도까지만 충전하면 체감 할인율이 " + ratePct.toFixed(1) + "%가 됩니다.");
    } else if (ch === lim) {
      notes.push("월 한도를 꽉 채웠어요. 한도를 넘겨 충전하면 인센티브가 붙지 않습니다.");
    } else {
      var maxMonth = lim * rate * share;
      notes.push("월 한도까지 " + fmtWon(lim - ch) + " 더 충전할 수 있어요. 한도까지 채우면 월 절약액이 " +
        fmtWon(maxMonth) + "이 됩니다.");
    }
    if (ratePct === 0) notes.push("인센티브율이 0%면 절약액도 0원입니다.");
    if (sharePct < 100 && ch > 0) notes.push("사용 비중 " + sharePct + "% 기준으로 계산했어요. 쓰지 않은 잔액은 다음 달로 이어집니다.");
    if (el.note) el.note.textContent = notes.join(" ");
  }

  function applyPreset(slug) {
    var p = presetBySlug(slug);
    if (!p) return;
    el.rate.value = p.rate;
    el.limit.value = p.limit;
    el.charge.value = p.limit;
    el.share.value = 100;
    setBasis(p);
    calc();
  }

  el.preset.addEventListener("change", function () { applyPreset(el.preset.value); });
  [el.rate, el.limit, el.charge, el.share].forEach(function (input) {
    input.addEventListener("input", calc);
    input.addEventListener("change", calc);
  });

  setBasis(presetBySlug(el.preset.value));
  calc();
})();
