// School spending lookup: one system's spending per student against the middle half of its 15 peers, its
// category mix against the peer median, and its enrollment split. Data from window.SD (school_dive*.csv).
(function () {
  var D = window.SD, S = D.sys, codes = Object.keys(S);
  var q = document.getElementById("sd-q"), list = document.getElementById("sd-list"), out = document.getElementById("sd-out");
  if (!q) return;
  var byName = {};
  codes.sort(function (a, b) { return S[a].n.localeCompare(S[b].n); }).forEach(function (c) {
    var o = document.createElement("option"); o.value = S[c].n; list.appendChild(o); byName[S[c].n.toLowerCase()] = c;
  });
  function money(v) { return (v < 0 ? "\u2212$" : "$") + Math.abs(Math.round(v)).toLocaleString("en-US"); }
  function signed(v) { return (v >= 0 ? "+" : "\u2212") + "$" + Math.abs(Math.round(v)).toLocaleString("en-US"); }
  function median(a) { a = a.slice().sort(function (x, y) { return x - y; }); var m = a.length / 2; return a.length % 2 ? a[Math.floor(m)] : (a[m - 1] + a[m]) / 2; }
  function q25(a, p) { a = a.slice().sort(function (x, y) { return x - y; }); var i = (a.length - 1) * p, lo = Math.floor(i); return a[lo] + (a[Math.min(lo + 1, a.length - 1)] - a[lo]) * (i - lo); }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }

  function chart(c) {
    var s = S[c], peers = s.p.map(function (p) { return S[p[0]]; });
    var W = out.clientWidth < 500 ? 360 : 720, H = W < 500 ? 230 : 260, L = W < 500 ? 50 : 64, R = W < 500 ? 26 : 132, T = 14, B = 30;
    var n = D.years.length, lo = [], hi = [], md = [];
    for (var i = 0; i < n; i++) {
      var v = peers.map(function (p) { return p.y[i]; });
      lo.push(q25(v, 0.25)); hi.push(q25(v, 0.75)); md.push(median(v));
    }
    var all = s.y.concat(lo, hi), mn = Math.min.apply(null, all) * 0.92, mx = Math.max.apply(null, all) * 1.05;
    var X = function (i) { return L + (W - L - R) * i / (n - 1); }, Y = function (v) { return T + (H - T - B) * (1 - (v - mn) / (mx - mn)); };
    var step = Math.pow(10, Math.floor(Math.log10((mx - mn) / 4))); [1, 2, 2.5, 5, 10].some(function (m) { if ((mx - mn) / (step * m) <= 5) { step *= m; return true; } });
    var g = ['<svg class="dchart" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + esc(s.n) + ' spending per student against its peers">'];
    for (var t = Math.ceil(mn / step) * step; t <= mx; t += step)
      g.push('<line x1="' + L + '" x2="' + (W - R) + '" y1="' + Y(t).toFixed(1) + '" y2="' + Y(t).toFixed(1) + '" stroke="var(--rule)"/><text x="' + (L - 6) + '" y="' + (Y(t) + 4).toFixed(1) + '" text-anchor="end" font-size="12" fill="var(--sub)">$' + (t / 1000).toFixed(t % 1000 ? 1 : 0) + 'K</text>');
    var band = "M" + lo.map(function (v, i) { return X(i).toFixed(1) + "," + Y(v).toFixed(1); }).join("L") + "L" + hi.map(function (v, i) { return X(i).toFixed(1) + "," + Y(v).toFixed(1); }).reverse().join("L") + "Z";
    g.push('<path d="' + band + '" fill="#e6dfd2"/>');
    g.push('<path d="M' + md.map(function (v, i) { return X(i).toFixed(1) + "," + Y(v).toFixed(1); }).join("L") + '" fill="none" stroke="var(--sub)" stroke-width="1.5" stroke-dasharray="5 4"/>');
    g.push('<line x1="' + X(D.detail).toFixed(1) + '" x2="' + X(D.detail).toFixed(1) + '" y1="' + T + '" y2="' + (H - B) + '" stroke="var(--rule)" stroke-dasharray="2 3"/>');
    g.push('<path d="M' + s.y.map(function (v, i) { return X(i).toFixed(1) + "," + Y(v).toFixed(1); }).join("L") + '" fill="none" stroke="var(--ink)" stroke-width="2.5"/>');
    s.y.forEach(function (v, i) { g.push('<circle cx="' + X(i).toFixed(1) + '" cy="' + Y(v).toFixed(1) + '" r="3" fill="var(--ink)"/>'); });
    var every = W < 500 ? 2 : 1;
    D.years.forEach(function (y, i) { if (i % every === 0 || i === n - 1) g.push('<text x="' + X(i).toFixed(1) + '" y="' + (H - 10) + '" text-anchor="middle" font-size="12" fill="var(--sub)">' + y + '</text>'); });
    if (W >= 500) {
      var a = Y(s.y[n - 1]) + 4, b = Y(md[n - 1]) + 4;
      if (Math.abs(a - b) < 16) { if (a <= b) b = a + 16; else a = b + 16; }
      g.push('<text x="' + (W - R + 8) + '" y="' + a.toFixed(1) + '" font-size="12.5" font-weight="700" fill="var(--ink)">' + money(s.y[n - 1]) + '</text>');
      g.push('<text x="' + (W - R + 8) + '" y="' + b.toFixed(1) + '" font-size="12" fill="var(--sub)">Peer median ' + money(md[n - 1]) + '</text>');
    }
    g.push("</svg>");
    return { svg: g.join(""), md: md };
  }

  function show(c) {
    var s = S[c]; if (!s) return;
    var ch = chart(c), n = D.years.length, last = D.years[n - 1];
    var rel = s.y[n - 1] / ch.md[n - 1];
    var h = ['<h3 class="sd-name">' + esc(s.n) + (s.link ? ' <a class="sd-link" href="' + s.link + '">System page</a>' : "") + '</h3>'];
    h.push('<p>' + money(s.y[n - 1]) + ' per student in ' + last + ', ' + Math.round(100 * rel) + '% of its peers\u2019 median of ' + money(ch.md[n - 1]) + '. ' +
      s.st[n - 1].toLocaleString("en-US") + ' students, against ' + s.st[0].toLocaleString("en-US") + ' in ' + D.years[0] + '.</p>');
    h.push('<p class="sd-key"><span><i class="k-me"></i>This system</span><span><i class="k-band"></i>Middle half of peers</span><span><i class="k-med"></i>Peer median</span></p>');
    h.push('<figure class="efig">' + ch.svg + '</figure>');
    if (s.d) {
      h.push('<p>Since ' + D.years[0] + ', spending per student moved ' + signed(s.d[0]) + '. Of that, ' + signed(s.d[1]) + ' came from total spending and ' +
        signed(s.d[2]) + ' from ' + (s.d[2] >= 0 ? "fewer" : "more") + ' students.' + (s.d18 ? ' Since ' + D.years[D.detail] + ', ' + signed(s.d18[0]) + ' (' + signed(s.d18[1]) + ' from spending, ' + signed(s.d18[2]) + ' from enrollment).' : "") + '</p>');
    }
    var pc = D.cats.map(function (_, k) { return median(s.p.map(function (p) { return S[p[0]].c[k]; })); });
    h.push('<div class="scroll"><table class="data"><thead><tr><th>' + last + ', per student</th><th class="num">This system</th><th class="num">Peer median</th></tr></thead><tbody>');
    D.cats.forEach(function (lab, k) { h.push('<tr><td>' + lab + '</td><td class="num">' + money(s.c[k]) + '</td><td class="num">' + money(pc[k]) + '</td></tr>'); });
    h.push('</tbody></table></div>');
    if (s.t[0] && s.t[1]) h.push('<p>Average teacher salary ' + money(s.t[0]) + ' in ' + D.years[D.detail] + ' and ' + money(s.t[1]) + ' in ' + last + '. Teachers per 100 students ' + s.t100[0].toFixed(2) + ' and ' + s.t100[1].toFixed(2) + '.</p>');
    h.push('<details><summary>The 15 peers</summary><ol class="sd-peers">' + s.p.map(function (p) {
      var o = S[p[0]]; return '<li>' + '<a href="#s=' + p[0] + '">' + esc(o.n) + '</a>' + ' <span class="note">distance ' + p[1].toFixed(2) + '</span></li>';
    }).join("") + '</ol></details>');
    out.innerHTML = h.join("");
    if (location.hash !== "#s=" + c) history.replaceState(null, "", "#s=" + c);
  }

  q.addEventListener("change", function () { var c = byName[q.value.trim().toLowerCase()]; if (c) show(c); });
  q.addEventListener("input", function () { var c = byName[q.value.trim().toLowerCase()]; if (c) show(c); });
  function key(c) { return S[c] ? c : codes.filter(function (k) { return k.split("+").indexOf(c) >= 0; })[0]; }
  function fromHash() { var m = location.hash.match(/^#s=([\d+-]+)$/); if (m) m[1] = key(m[1]); if (m && m[1]) { q.value = S[m[1]].n; show(m[1]); return true; } return false; }
  window.addEventListener("hashchange", fromHash);
  fromHash();
})();
