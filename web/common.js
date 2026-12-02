/* مرقوم · ما تشترك فيه الصفحات: الشعار والوضع الليلي */
'use strict';
/* ---------- الشعار (الصيغة ج) ---------- */
function drawLogo() {
  const f = n => +n.toFixed(2), P = Math.PI, C = 60;
  const around = (n, el, off = 0) => { let o = ''; for (let i = 0; i < n; i++) o += `<g transform="rotate(${f(off + i * 360 / n)} ${C} ${C})">${el}</g>`; return o; };
  const bud = (y0 = 26) => `<path class="i" d="M60 ${y0-17} C56.6 ${y0-12} 56.6 ${y0-6} 60 ${y0-1} C63.4 ${y0-6} 63.4 ${y0-12} 60 ${y0-17} Z"/><circle class="a" cx="60" cy="${y0-20.5}" r="1.8"/><path class="i" d="M60 ${y0+1} C55 ${y0-5} 49 ${y0-6} 45 ${y0-2.5} C48.5 ${y0-1.5} 52 ${y0-1} 60 ${y0+3} Z"/><path class="i" d="M60 ${y0+1} C65 ${y0-5} 71 ${y0-6} 75 ${y0-2.5} C71.5 ${y0-1.5} 68 ${y0-1} 60 ${y0+3} Z"/>`;
  const curls = (y0 = 27) => `<path class="si" stroke-width="1.6" stroke-linecap="round" d="M60 ${y0} C54 ${y0-2} 49 ${y0-6} 49 ${y0-10} C49 ${y0-13} 52.5 ${y0-13.5} 53.5 ${y0-11} M60 ${y0} C66 ${y0-2} 71 ${y0-6} 71 ${y0-10} C71 ${y0-13} 67.5 ${y0-13.5} 66.5 ${y0-11}"/><circle class="a" cx="60" cy="${y0-6}" r="2.2"/>`;
  const R = 33, r = 25.5;
  let s = `<circle cx="60" cy="60" r="${R}" class="bb"/><circle cx="60" cy="60" r="${R}" class="si" stroke-width="2.4"/><circle cx="60" cy="60" r="${r}" class="si" stroke-width="1.2"/>`;
  for (let i = 0; i < 60; i++) {
    const a = i * 6 * P / 180 - P / 2, c = Math.cos(a), sn = Math.sin(a), first = i === 0, long = i % 4 === 0, r1 = long ? r + .6 : r + 2, r2 = R - 1.6;
    s += `<line x1="${f(60 + r1 * c)}" y1="${f(60 + r1 * sn)}" x2="${f(60 + r2 * c)}" y2="${f(60 + r2 * sn)}" class="${first ? 'sa' : 'si'}" stroke-width="${first ? 2 : long ? 1.2 : .7}" stroke-linecap="round"/>`;
  }
  s += `<text class="waqf m" x="0" y="0" direction="ltr" font-family="'Amiri Quran','Amiri',serif" font-size="100">&#xA0;&#x06D8;</text>`;
  document.querySelectorAll('svg.logo').forEach(el => el.innerHTML = around(4, bud(26)) + around(4, curls(27), 45) + s);
  const centre = () => {
    const cv = document.createElement('canvas').getContext('2d'); cv.font = "100px 'Amiri Quran', 'Amiri', serif";
    const m = cv.measureText(' ۘ'), L = -m.actualBoundingBoxLeft, Rr = m.actualBoundingBoxRight, T = -m.actualBoundingBoxAscent, B = m.actualBoundingBoxDescent, w = Rr - L, h = B - T;
    if (!(w > 0 && h > 0)) return;
    const k = 40 / Math.max(w, h);
    document.querySelectorAll('text.waqf').forEach(t => t.setAttribute('transform', `translate(${f(60 - (L + w / 2) * k)} ${f(60 - (T + h / 2) * k)}) scale(${f(k)})`));
  };
  centre();
  if (document.fonts) document.fonts.load("100px 'Amiri Quran'", 'ۘ').then(centre).catch(() => {});
}

/* ---------- الوضع الليلي ---------- */
function initTheme() {
  try { const t = localStorage.getItem('marqum-theme'); if (t) document.documentElement.dataset.theme = t; } catch (e) {}
  const b = document.getElementById('btn-theme');
  if (b && !b.onclick) b.onclick = () => {
    const d = document.documentElement.dataset.theme ? document.documentElement.dataset.theme === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches;
    document.documentElement.dataset.theme = d ? 'light' : 'dark';
    try { localStorage.setItem('marqum-theme', d ? 'light' : 'dark'); } catch (e) {}
  };
}
