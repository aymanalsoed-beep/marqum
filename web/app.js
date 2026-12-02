/* مرقوم · المصحف التفاعلي */
'use strict';
const $ = s => document.querySelector(s);
const ar = n => n == null ? '' : Number(n).toLocaleString('ar-EG', {useGrouping: false});
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const CS_COLOR = {2: '--c-m2', 3: '--c-mk', 6: '--c-ku', 8: '--c-ba', 9: '--c-ba'};
const LAY_NAME = {v1: 'طبعة 1405هـ', v2: 'طبعة 1421هـ'};
const store = {get(k) { try { return localStorage.getItem('marqum-' + k); } catch (e) { return null; } },
               set(k, v) { try { localStorage.setItem('marqum-' + k, v); } catch (e) {} }};

let META, RW = {}, CSI = {}, SCH = {};
const S = {lay: 'v2', page: 1, rw: 1, sel: null, diff: true, count: true, div: true};
const cache = {}, fonts = {}, toks = new Map();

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

/* ---------- البيانات والخطوط ---------- */
async function getPage(lay, n) {
  const k = lay + n;
  if (!cache[k]) cache[k] = fetch(`data/${lay}/${n}.json`).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); });
  return cache[k];
}
function pageFont(lay, n) {
  const fam = `pg-${lay}-${n}`;
  if (!fonts[fam]) {
    const ff = new FontFace(fam, `url(fonts/pages/${lay}/p${n}.ttf)`, {display: 'block'});
    fonts[fam] = ff.load().then(x => { document.fonts.add(x); return fam; }).catch(() => fam);
  }
  return fonts[fam];
}
function injectFontFaces() {
  let css = `@font-face{font-family:"quran-common";src:url(fonts/quran-common.ttf);font-display:block}
@font-face{font-family:"surah-name-v2";src:url(fonts/surah-name-v2.ttf);font-display:block}`;
  for (const r of META.riwayat) css += `@font-face{font-family:"rw-${r.font}";src:url(fonts/riwayat/${r.font}.ttf);font-display:swap}`;
  const st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
}

/* ---------- العرض ---------- */
const textOf = (w, rw) => {
  if (rw === 1) return w.h;
  if (w.t && rw in w.t) return w.t[rw] === 0 ? null : w.t[rw];
  return w.h;
};
const nq = x => x == null ? x : x.replace(/ى/g, 'ي');
// نوع الفرق في الكلمة: dr اختلاف في هيكل الرسم، dn اختلاف في النقط يحتمله الرسم
// في خط الصفحة (حفص) يُعلَّم كل موضع فيه فرق بين الروايات، وفي غيره ما خالفت فيه الرواية المختارة حفصًا
function diffClass(w, rw) {
  if (w.r) return (rw === 1 || (w.r[rw] !== undefined && w.r[rw] !== w.r[1])) ? 'dr' : '';
  if (w.n) return (rw === 1 || (w.n[rw] !== undefined && nq(w.n[rw]) !== nq(w.n[1]))) ? 'dn' : '';
  return '';
}

function lineHTML(L, glyph, rw) {
  if (L.t === 's') {
    const n = String(L.s).padStart(3, '0');
    return `<div class="ln hdr"><span class="fr">header</span><span class="nm">surah${n}</span></div>`;
  }
  if (L.t === 'b') return `<div class="ln bsm">﷽</div>`;
  const cs = RW[rw].count, sc = RW[rw].scheme;
  let h = '', main = '', dots = '';
  for (const w of L.k) {
    if (w.m !== undefined) {           // رأس آية من خط الصفحة (حفص)
      if (glyph) h += `<span class="mk">${w.g}</span>`;
      continue;
    }
    toks.set(w.i, w);
    if (w.v) {
      if (sc && w.v[sc] && !main) main = divMarker(sc, w.v[sc]);
      if (S.div) for (const sid in w.v) if (+sid !== sc) dots += `<i style="background:var(--s${sid})" title="${esc(divLabel(+sid, w.v[sid], true))}"></i>`;
    }
    const cls = ['w'];
    if (S.count && w.d) cls.push('cd');
    if (S.sel === w.i) cls.push('on');
    if (glyph) {
      if (!w.g) continue;               // كلمة ليست في مصحف حفص، أو موصولة بما قبلها في خط الصفحة
      if (S.diff) cls.push(diffClass(w, 1));
      h += `<span class="${cls.join(' ')}" data-i="${w.i}">${w.g}</span>`;
    } else {
      let t = textOf(w, rw);
      if (t == null) {
        if (!S.diff || !w.h) continue;
        cls.push('ab'); t = w.h;
      } else if (S.diff) cls.push(diffClass(w, rw));
      if (w.v && sc && w.v[sc]) h += `<span class="mk hz">۞</span>`;
      h += `<span class="${cls.join(' ')}" data-i="${w.i}">${esc(t)}</span>`;
      if (w.e && w.e[cs] && !(w.bas && !w.e[cs])) h += `<span class="mk">۝${ar(w.e[cs])}</span>`;
    }
  }
  const mg = main || dots ? `<span class="mg">${main}${dots ? `<span class="dots">${dots}</span>` : ''}</span>` : '';
  return `<div class="ln${L.c ? ' c' : ''}">${h}${mg}</div>`;
}

/* ---------- التحزيب ---------- */
const QTR = ['الحزب', 'ربع الحزب', 'نصف الحزب', 'ثلاثة أرباع الحزب'];
function divLabel(sid, k, withScheme) {
  const sch = SCH[sid];
  let t;
  if (sch.mash) {
    const hz = Math.floor((k - 1) / 4) + 1;
    t = `${QTR[(k - 1) % 4]} ${ar(hz)}` + ((k - 1) % 8 === 0 ? ` (الجزء ${ar((k - 1) / 8 + 1)})` : '');
  } else t = 'علامة ثُمن';
  return withScheme ? `${schemeShort(sch)}: ${t}` : t;
}
const schemeShort = sch => sch.mash ? 'المشارقة' : sch.riwayat.map(e => RW[e].name).join(' و');
function divMarker(sid, k) {
  const sch = SCH[sid];
  let sub = '';
  if (sch.mash) {
    const q = (k - 1) % 4, hz = Math.floor((k - 1) / 4) + 1;
    sub = q === 0 ? `حزب ${ar(hz)}` : ['', '¼', '½', '¾'][q];
  }
  return `<span class="dm" title="${esc(divLabel(sid, k, true))}"><b>۞</b>${sub ? `<small>${sub}</small>` : ''}</span>`;
}
function hizbOf(data) {
  // الربع الجاري عند أول الصفحة، أو الربع الذي تبدأ به الصفحة
  const sid = META.schemes[0].id;
  let r = data.r || 1;
  const L = data.l.find(x => x.t === 'a'), f = L && L.k.find(x => x.i);
  if (f && f.v && f.v[sid]) r = f.v[sid];
  return Math.floor((r - 1) / 4) + 1;
}

function juzOf(page) {
  const js = META.layouts[S.lay].juz_start; let j = 1;
  for (let i = 1; i <= 30; i++) if (js[i] && js[i] <= page) j = i;
  return j;
}
function surahOf(data) {
  for (const L of data.l) if (L.t === 'a') for (const w of L.k) if (w.s) return w.s;
  for (const L of data.l) if (L.t === 's') return L.s;
  return 1;
}

function pageHTML(data, glyph, rw, fam) {
  const s = surahOf(data), sname = META.surahs[s - 1].name;
  const body = data.l.map(L => lineHTML(L, glyph, rw)).join('');
  return `<article class="pg" data-p="${data.p}">
    <div class="pg-h"><span>سورة ${esc(sname)}</span><span>الحزب ${ar(hizbOf(data))} · الجزء ${ar(juzOf(data.p))}</span></div>
    <div class="frame ${glyph ? 'gl' : 'tx'}" style="font-family:${glyph ? `'${fam}'` : `'rw-${RW[rw].font}'`}">${body}</div>
    <div class="pg-f">${ar(data.p)}</div></article>`;
}

function fit(pg) {
  const fr = pg.querySelector('.frame');
  const W = fr.clientWidth - 16;
  fr.style.fontSize = (W / 14) + 'px';
  let worst = 0;
  fr.querySelectorAll('.ln:not(.hdr):not(.bsm)').forEach(ln => {
    let sum = 0; for (const c of ln.children) sum += c.getBoundingClientRect().width;
    if (ln.classList.contains('c')) sum += parseFloat(getComputedStyle(ln).columnGap || 0) * (ln.children.length - 1);
    worst = Math.max(worst, sum / ln.clientWidth);
  });
  if (worst > 0) fr.style.fontSize = (W / 14 / worst * (fr.classList.contains('gl') ? 0.99 : 0.94)) + 'px';
}

let renderSeq = 0;
async function render() {
  const seq = ++renderSeq, two = window.innerWidth >= 1150;
  const L = META.layouts[S.lay], max = L.pages;
  S.page = Math.min(Math.max(1, S.page), max);
  const pages = two ? [S.page % 2 ? S.page : S.page - 1].flatMap(p => p + 1 <= max ? [p, p + 1] : [p]) : [S.page];
  const glyph = S.rw === 1;
  const sp = $('#spread');
  if (!sp.children.length) sp.innerHTML = '<div class="loading">جارٍ التحميل…</div>';
  let datas;
  try {
    datas = await Promise.all(pages.map(p => getPage(S.lay, p)));
    if (glyph) await Promise.all(pages.map(p => pageFont(S.lay, p)));
    else await document.fonts.load(`20px 'rw-${RW[S.rw].font}'`, 'بسم');
    await document.fonts.load('20px "quran-common"', 'header');
  } catch (e) {
    if (seq === renderSeq) sp.innerHTML = '<div class="loading">تعذّر تحميل الصفحة. حاول مرة أخرى.</div>';
    return;
  }
  if (seq !== renderSeq) return;
  sp.classList.toggle('two', pages.length > 1);
  sp.innerHTML = datas.map(d => pageHTML(d, glyph, S.rw, `pg-${S.lay}-${d.p}`)).join('');
  sp.querySelectorAll('.pg').forEach(fit);
  syncControls(datas[0]);
  // تحميل الصفحات المجاورة مسبقًا
  for (const p of [pages[pages.length - 1] + 1, pages[0] - 1]) if (p >= 1 && p <= max) { getPage(S.lay, p); if (glyph) pageFont(S.lay, p); }
}

function syncControls(data) {
  $('#page').value = S.page;
  $('#surah').value = surahOf(data);
  $('#juz').value = juzOf(data.p);
  $('#hizb').value = hizbOf(data);
  $('#riwaya').value = S.rw;
  $('#layout').value = S.lay;
  const r = RW[S.rw], cs = CSI[r.count];
  $('#mode-note').innerHTML = S.rw === 1
    ? `صفحات مصحف المدينة <b>${LAY_NAME[S.lay]}</b> بخط صفحاته، ورؤوس الآي على العدّ الكوفي.`
    : `صفحات مصحف المدينة ${LAY_NAME[S.lay]} وأسطره للمقارنة، والنص <b>برواية ${esc(r.name)}</b> من مصحف المجمع، ورؤوس الآي على <b>${esc(cs.name)}</b>${cs.provisional ? ' (مؤقت)' : ''}.`;
  const h = `#${S.lay}/${S.page}/${S.rw}`;
  if (location.hash !== h) history.replaceState(null, '', h);
  store.set('rw', S.rw); store.set('lay', S.lay);
}

function go(p) { S.page = p; render(); }

/* ---------- لوحة الكلمة ---------- */
function showWord(id) {
  const w = toks.get(id); if (!w) return;
  S.sel = id;
  document.querySelectorAll('.w.on').forEach(e => e.classList.remove('on'));
  document.querySelectorAll(`.w[data-i="${id}"]`).forEach(e => e.classList.add('on'));
  const sur = META.surahs[w.s - 1], ku = w.a[META.count_systems.findIndex(c => c.id === 6)];
  const big = w.h || textOf(w, S.rw) || Object.values(w.t || {}).find(Boolean);
  let h = `<h2>سورة ${esc(sur.name)}</h2><p class="loc">${w.bas ? 'البسملة' : `الآية ${ar(ku)} في العدّ الكوفي`}</p>
    <div class="big" style="font-family:'rw-${RW[S.rw].font}'">${esc(textOf(w, S.rw) || big)}</div>`;

  // الروايات
  h += `<h3>الكلمة في الروايات السبع</h3><table class="rw">`;
  const hr = w.r ? w.r[1] : undefined;
  for (const r of META.riwayat) {
    const t = textOf(w, r.id);
    let tags = '';
    if (t == null) tags = '<span class="tag m">ليست في مصحفها</span>';
    else if (w.r && w.r[r.id] !== undefined && w.r[r.id] !== hr) tags = `<span class="tag r">${esc(w.r[r.id])}</span>`;
    else if (w.n && w.n[r.id] !== undefined && nq(w.n[r.id]) !== nq(w.n[1])) tags = `<span class="tag g">${esc(w.n[r.id])}</span>`;
    h += `<tr class="${r.id === S.rw ? 'cur' : ''}"><td>${esc(r.name)}</td><td class="qt" style="font-family:'rw-${r.font}'">${t == null ? '—' : esc(t)}</td><td>${tags}</td></tr>`;
  }
  h += `</table>`;
  if (w.r) {
    const groups = {};
    for (const r of META.riwayat) if (w.r[r.id] !== undefined) (groups[w.r[r.id]] ||= []).push(r.name);
    h += `<div class="callout" style="border-color:var(--dabt)"><b>اختلاف في هيكل الرسم بين المصاحف:</b> ${Object.entries(groups).map(([k, v]) => `«${esc(k)}» عند ${v.join('، ')}`).join('؛ و')}.</div>`;
  } else if (w.n) {
    const groups = {};
    for (const r of META.riwayat) if (w.n[r.id] !== undefined) (groups[nq(w.n[r.id])] ||= []).push(r.name);
    h += `<div class="callout" style="border-color:var(--gold)"><b>الرسم واحد والنقط مختلف</b>، فالرسم يحتمل القراءتين: ${Object.entries(groups).map(([k, v]) => `«${esc(k)}» عند ${v.join('، ')}`).join('؛ و')}.</div>`;
  }

  // العدّ
  h += `<h3>رقم الآية في كل عدّ</h3><div class="cnt">`;
  META.count_systems.forEach((c, i) => {
    const end = w.e && w.e[c.id];
    h += `<i style="background:var(${CS_COLOR[c.id]})"></i><span>${esc(c.name)}${c.provisional ? ' <span class="tag m">مؤقت</span>' : ''}</span><b>${w.a[i] == null ? '<span class="muted">لا تُعدّ</span>' : ar(w.a[i]) + (end ? ' ۝' : '')}</b>`;
  });
  h += `</div>`;
  if (w.d) {
    const yes = [], no = [];
    for (const c of META.count_systems) if (c.id in w.d) (w.d[c.id] ? yes : no).push(c.name);
    h += `<div class="callout"><b>موضع خلاف في العدّ:</b> رأس آية في ${yes.join('، ') || '—'}، وليست رأس آية في ${no.join('، ') || '—'}.</div>`;
  }

  // التحزيب
  if (w.v) {
    h += `<h3>التحزيب في المصاحف</h3><div class="cnt">`;
    for (const sch of META.schemes) {
      const k = w.v[sch.id];
      h += `<i style="background:var(--s${sch.id})"></i><span>${esc(schemeShort(sch))}</span><b style="font-family:var(--ui);font-size:13px">${k ? esc(divLabel(sch.id, k)) : '<span class="muted">لا يبدأ هنا قسم</span>'}</b>`;
    }
    h += `</div>`;
    if (META.schemes.some(sch => !w.v[sch.id])) h += `<p class="muted">موضع خلاف بين المصاحف: بعضها يبدأ هنا قسمًا وبعضها لا.</p>`;
  }

  // القراءات
  if (w.q) {
    h += `<h3>أوجه القراءة</h3><table class="rw">`;
    for (const [rd, who] of w.q) h += `<tr><td class="qt" style="font-family:'rw-hafs'">${esc(rd)}</td><td>${esc(who || '')}</td></tr>`;
    h += `</table>`;
  }

  // الطبعات
  const other = S.lay === 'v2' ? 'v1' : 'v2';
  const here = findPos(w.i);
  h += `<h3>موضعها في طبعتي مصحف المدينة</h3><div class="cnt" style="grid-template-columns:1fr auto">`;
  h += `<span>${LAY_NAME[S.lay]}</span><b>ص ${ar(here[0])} · س ${ar(here[1])}</b>`;
  if (w.x) h += `<span>${LAY_NAME[other]}</span><b>ص ${ar(w.x[0])} · س ${ar(w.x[1])}</b>`;
  h += `</div>`;
  if (w.x && here[0] !== w.x[0]) h += `<p class="muted">انتقلت هذه الكلمة إلى صفحة أخرى بين الطبعتين.</p>`;
  else if (w.x && here[1] !== w.x[1]) h += `<p class="muted">تغيّر سطرها بين الطبعتين.</p>`;

  $('#panel-body').innerHTML = h;
  $('#panel').hidden = false;
  $('#panel').scrollTop = 0;
}
function findPos(id) {
  const el = document.querySelector(`.w[data-i="${id}"]`);
  if (!el) return [S.page, '?'];
  const pg = el.closest('.pg'), ln = el.closest('.ln');
  return [+pg.dataset.p, [...pg.querySelectorAll('.ln')].indexOf(ln) + 1];
}
function closePanel() {
  $('#panel').hidden = true; S.sel = null;
  document.querySelectorAll('.w.on').forEach(e => e.classList.remove('on'));
}

/* ---------- الفهرس ---------- */
function buildIndex() {
  const cs = META.count_systems, L = META.layouts[S.lay];
  let h = `<thead><tr><th>#</th><th>السورة</th><th>الصفحة</th>${cs.map(c => `<th><i style="background:var(${CS_COLOR[c.id]})"></i>${esc(c.name.replace(/\s*\(.*\)/, ''))}</th>`).join('')}</tr></thead><tbody>`;
  for (const s of META.surahs) {
    const vals = cs.map(c => s.ayat[c.id]), diff = new Set(vals).size > 1;
    h += `<tr data-s="${s.n}"><td>${ar(s.n)}</td><td class="nm">${esc(s.name)}</td><td>${ar(L.surah_start[s.n])}</td>${vals.map(v => `<td class="${diff ? 'df' : ''}">${ar(v)}</td>`).join('')}</tr>`;
  }
  $('#index-table').innerHTML = h + '</tbody>';
}

/* ---------- البدء ---------- */
function readHash() {
  const m = location.hash.match(/^#(v[12])\/(\d+)(?:\/(\d+))?/);
  if (m) { S.lay = m[1]; S.page = +m[2]; if (m[3] && RW[+m[3]]) S.rw = +m[3]; return true; }
  return false;
}
async function init() {
  const t = store.get('theme'); if (t) document.documentElement.dataset.theme = t;
  drawLogo();
  META = await fetch('data/meta.json').then(r => r.json());
  META.riwayat.forEach(r => RW[r.id] = r);
  META.count_systems.forEach(c => CSI[c.id] = c);
  META.schemes.forEach(c => SCH[c.id] = c);
  injectFontFaces();
  $('#riwaya').innerHTML = META.riwayat.map(r => `<option value="${r.id}">${esc(r.name)}</option>`).join('');
  $('#surah').innerHTML = META.surahs.map(s => `<option value="${s.n}">${ar(s.n)}. ${esc(s.name)}</option>`).join('');
  $('#juz').innerHTML = Array.from({length: 30}, (_, i) => `<option value="${i + 1}">${ar(i + 1)}</option>`).join('');
  $('#hizb').innerHTML = Array.from({length: 60}, (_, i) => `<option value="${i + 1}">${ar(i + 1)}</option>`).join('');
  if (!readHash()) {
    const rw = +store.get('rw'), lay = store.get('lay');
    if (RW[rw]) S.rw = rw; if (lay === 'v1' || lay === 'v2') S.lay = lay;
  }
  const step = () => window.innerWidth >= 1150 ? 2 : 1;
  $('#prev').onclick = () => go(S.page - step());
  $('#next').onclick = () => go(S.page + step());
  $('#page').onchange = e => go(+e.target.value || 1);
  $('#surah').onchange = e => go(META.layouts[S.lay].surah_start[e.target.value]);
  $('#juz').onchange = e => go(META.layouts[S.lay].juz_start[e.target.value]);
  $('#hizb').onchange = e => go(META.layouts[S.lay].hizb_start[e.target.value]);
  $('#riwaya').onchange = e => { S.rw = +e.target.value; render().then(() => S.sel && showWord(S.sel)); };
  $('#layout').onchange = e => {
    // الانتقال إلى الصفحة التي فيها الكلمة نفسها في الطبعة الأخرى
    const first = document.querySelector('.pg .w'), w = first && toks.get(+first.dataset.i);
    S.lay = e.target.value; if (w && w.x) S.page = w.x[0];
    buildIndex(); closePanel(); render();
  };
  $('#ly-diff').onchange = e => { S.diff = e.target.checked; render(); };
  $('#ly-count').onchange = e => { S.count = e.target.checked; render(); };
  $('#ly-div').onchange = e => { S.div = e.target.checked; render(); };
  $('#btn-theme').onclick = () => {
    const dark = document.documentElement.dataset.theme ? document.documentElement.dataset.theme === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches;
    document.documentElement.dataset.theme = dark ? 'light' : 'dark'; store.set('theme', dark ? 'light' : 'dark');
  };
  $('#btn-index').onclick = () => { $('#index').hidden = false; };
  $('#btn-about').onclick = () => { $('#about').hidden = false; };
  document.querySelectorAll('.drawer').forEach(d => d.addEventListener('click', e => {
    if (e.target === d || e.target.closest('[data-close]')) d.hidden = true;
  }));
  $('#index-table').addEventListener('click', e => {
    const tr = e.target.closest('tr[data-s]'); if (!tr) return;
    $('#index').hidden = true; go(META.layouts[S.lay].surah_start[tr.dataset.s]);
  });
  $('#panel-x').onclick = closePanel;
  $('#spread').addEventListener('click', e => { const w = e.target.closest('.w'); if (w) showWord(+w.dataset.i); });
  document.addEventListener('keydown', e => {
    if (e.target.matches('input,select')) return;
    if (e.key === 'ArrowLeft') go(S.page + step());
    else if (e.key === 'ArrowRight') go(S.page - step());
    else if (e.key === 'Escape') { closePanel(); document.querySelectorAll('.drawer').forEach(d => d.hidden = true); }
  });
  let tx = null;
  $('#spread').addEventListener('touchstart', e => { tx = e.touches[0].clientX; }, {passive: true});
  $('#spread').addEventListener('touchend', e => {
    if (tx == null) return; const dx = e.changedTouches[0].clientX - tx; tx = null;
    if (Math.abs(dx) > 60) go(S.page + (dx > 0 ? step() : -step()));
  });
  window.addEventListener('hashchange', () => { if (readHash()) render(); });
  let rt; window.addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(render, 150); });
  buildIndex();
  render();
}
init();
