/* مرقوم · المصحف التفاعلي */
'use strict';
const $ = s => document.querySelector(s);
const ar = n => n == null ? '' : Number(n).toLocaleString('ar-EG', {useGrouping: false});
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const CS_COLOR = {1: '--c-m1', 2: '--c-m2', 3: '--c-mk', 4: '--c-sh', 5: '--c-ba', 6: '--c-ku'};
const LAY_NAME = {v1: 'طبعة 1405هـ', v2: 'طبعة 1421هـ'};
const store = {get(k) { try { return localStorage.getItem('marqum-' + k); } catch (e) { return null; } },
               set(k, v) { try { localStorage.setItem('marqum-' + k, v); } catch (e) {} }};

let META, RW = {}, CSI = {}, SCH = {}, KI = 0, DABT = null, SRCH = null, AYAT = null, SHW = null, SHWP = null, WQ = null, WQP = null;
const READY = new Set();
const S = {lay: 'v2', page: 1, rw: 1, sel: null, diff: true, count: true, div: true, hl: null};
const cache = {}, fonts = {}, toks = new Map();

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
    fonts[fam] = ff.load().then(x => { document.fonts.add(x); READY.add(fam); return fam; }).catch(() => fam);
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
  const cs = RW[rw].count, sc = RW[rw].scheme, ccs = glyph ? 6 : cs;   // خط الصفحة رؤوسه على العدّ الكوفي
  let h = '', main = '', dots = '', cx = false, dx = false, kpend = '';
  for (const w of L.k) {
    if (w.m !== undefined) {           // رأس آية من خط الصفحة (حفص)
      if (glyph) h += `<span class="mk${kpend ? ' kh' : ''}">${w.g}${kpend}</span>`;
      kpend = '';
      continue;
    }
    toks.set(w.i, w);
    if (w.v) {
      if (sc && w.v[sc] && !main) main = divMarker(sc, w.v[sc]);
      if (S.div) for (const sid in w.v) if (+sid !== sc) dots += `<i style="--sc:var(--s${sid})" title="${esc(divLabel(+sid, w.v[sid], true))}">۞</i>`;
      if (S.div && divDiff(w)) dx = true;
    }
    if (S.count && w.d) cx = true;
    const cls = ['w'];
    if (S.sel === w.i) cls.push('on');
    if (S.hl && w.s === S.hl[0] && w.a[KI] === S.hl[1] && !w.bas) cls.push('hl');
    // موضع خلاف في العدّ: علامة بين الكلمتين، وفوقها رموز الأعداد التي تعدّه رأس آية
    let kd = '';
    if (S.count && w.d) {
      const on = !!w.d[ccs];
      kd = kdMark(w, on);
      if (!on) cls.push('cd');
    }
    const inner = kd && !w.d[ccs] ? kd : '';
    kpend = kd && w.d[ccs] ? kd : '';
    if (glyph) {
      if (!w.g) continue;               // كلمة ليست في مصحف حفص، أو موصولة بما قبلها في خط الصفحة
      if (S.diff) cls.push(diffClass(w, 1));
      h += `<span class="${cls.join(' ')}" data-i="${w.i}">${w.g}${inner}</span>`;
    } else {
      let t = textOf(w, rw);
      if (t == null) {
        if (!S.diff || !w.h) continue;
        cls.push('ab'); t = w.h;
      } else if (S.diff) cls.push(diffClass(w, rw));
      if (w.v && sc && w.v[sc]) h += `<span class="mk hz" title="${esc(divLabel(sc, w.v[sc], true))}">۞</span>`;
      h += `<span class="${cls.join(' ')}" data-i="${w.i}">${esc(t)}${inner}</span>`;
      if (w.e && w.e[cs] && !(w.bas && !w.e[cs])) { h += `<span class="mk${kpend ? ' kh' : ''}">۝${ar(w.e[cs])}${kpend}</span>`; }
      kpend = '';
    }
  }
  const fl = (cx ? '<i class="lg cx" title="في هذا السطر موضع اختلفت فيه المصاحف في العدّ"></i>' : '') +
             (dx ? '<i class="lg dx" title="في هذا السطر قسم يبدأ في بعض المصاحف دون بعض"></i>' : '');
  const mg = main || dots || fl ? `<span class="mg">${main}${dots ? `<span class="dots">${dots}</span>` : ''}${fl ? `<span class="fl">${fl}</span>` : ''}</span>` : '';
  return `<div class="ln${L.c ? ' c' : ''}">${h}${mg}</div>`;
}

// رموز الأعداد في علامة الخلاف
const CS_AB = {1: 'مد١', 2: 'مد٢', 3: 'مك', 4: 'دم', 5: 'بص', 6: 'كو'};
function kdMark(w, on) {
  const yes = [], no = [];
  for (const c of META.count_systems) if (c.id in w.d) (w.d[c.id] ? yes : no).push(c);
  const tip = `خلاف في العدّ: رأس آية عند ${yes.map(c => c.name).join('، ') || '—'}، وليست رأس آية عند ${no.map(c => c.name).join('، ') || '—'}`;
  const ab = yes.map(c => `<em style="color:var(${CS_COLOR[c.id]})">${CS_AB[c.id]}</em>`).join('');
  return `<i class="kd${on ? ' on' : ''}" data-i="${w.i}" title="${esc(tip)}"><b>${ab || '—'}</b></i>`;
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
    sub = q === 0 ? `الحزب ${ar(hz)}` : `${['', '¼', '½', '¾'][q]} الحزب ${ar(hz)}`;
  } else sub = 'ثُمن';
  return `<span class="dm" title="${esc(divLabel(sid, k, true))}"><b>۞</b>${sub ? `<small>${sub}</small>` : ''}</span>`;
}
// موضع خلاف في التحزيب: ثُمن في بعض مصاحف المغاربة دون بعض، أو ربع للمشارقة لا يقابله ثُمن عند أحد منهم.
// ويُستثنى أول السورة لأن أثمان أوائل السور ناقصة من ملفات المجمع للمغاربة (w.f تضعه markFirst)
function divDiff(w) {
  if (!w.v) return false;
  const mash = META.schemes.find(x => x.mash).id, mag = META.schemes.filter(x => !x.mash).map(x => x.id);
  const n = mag.filter(id => w.v[id]).length;
  if (n && n < mag.length) return !w.f;
  return !!w.v[mash] && !n && !w.f;
}
function markFirst(data) {
  let prev = null;
  for (const L of data.l) {
    if (L.t === 's') { prev = -1; continue; }
    for (const w of L.k || []) {
      if (!w.i) continue;
      if (w.bas) { w.f = true; continue; }
      if (prev === null) prev = w.s;
      w.f = prev !== w.s; prev = w.s;
    }
  }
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
function firstAyah(data, s) {
  for (const L of data.l) if (L.t === 'a') for (const w of L.k) if (w.s === s && w.a && w.a[KI]) return w.a[KI];
  return 1;
}
function surahOf(data) {
  for (const L of data.l) if (L.t === 'a') for (const w of L.k) if (w.s) return w.s;
  for (const L of data.l) if (L.t === 's') return L.s;
  return 1;
}

function pageHTML(data, glyph, rw, fam) {
  const s = surahOf(data), sname = META.surahs[s - 1].name;
  markFirst(data);
  const mashRw = !RW[rw].scheme || SCH[RW[rw].scheme].mash;
  const body = data.l.map(L => lineHTML(L, glyph, rw)).join('');
  return `<article class="pg" data-p="${data.p}">
    <div class="pg-h"><span>سورة ${esc(sname)}</span><span>${mashRw ? `الحزب ${ar(hizbOf(data))} · الجزء ${ar(juzOf(data.p))}` : 'على أثمان المغاربة'}</span></div>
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
  const want = S.rw === 1, fontsP = want ? Promise.all(pages.map(p => pageFont(S.lay, p))) : null;
  const glyph = want && pages.every(p => READY.has(`pg-${S.lay}-${p}`));
  const sp = $('#spread');
  if (!sp.children.length) sp.innerHTML = '<div class="loading">جارٍ التحميل…</div>';
  syncNav();
  let datas;
  try {
    datas = await Promise.all(pages.map(p => getPage(S.lay, p)));
    if (!glyph) await document.fonts.load(`20px 'rw-${RW[S.rw].font}'`, 'بسم');
    await document.fonts.load('20px "quran-common"', 'header');
  } catch (e) {
    if (seq === renderSeq) sp.innerHTML = '<div class="loading">تعذّر تحميل الصفحة. حاول مرة أخرى.</div>';
    return;
  }
  if (seq !== renderSeq) return;
  sp.classList.toggle('two', pages.length > 1);
  sp.innerHTML = datas.map(d => pageHTML(d, glyph, S.rw, `pg-${S.lay}-${d.p}`)).join('');
  sp.querySelectorAll('.pg').forEach(fit);
  S.pd = datas;
  syncControls(datas[0]);
  if (S.pend && toks.has(S.pend)) { const id = S.pend; S.pend = null; showWord(id); document.querySelector(`.w[data-i="${id}"]`)?.scrollIntoView({block: 'center'}); }
  sp.classList.toggle('pre', want && !glyph);
  if (want && !glyph) fontsP.then(() => { if (seq === renderSeq) render(); });
  // تحميل الصفحات المجاورة مسبقًا
  for (const p of [pages[pages.length - 1] + 1, pages[0] - 1]) if (p >= 1 && p <= max) { getPage(S.lay, p); if (glyph) pageFont(S.lay, p); }
}

function syncControls(data) {
  $('#page').value = S.page;
  $('#surah').value = surahOf(data);
  const has = n => (S.pd || [data]).some(d => d.l.some(L => (L.t === 's' && L.s === n) || (L.k && L.k.some(w => w.s === n))));
  const bs = S.ns && has(S.ns) ? S.ns : surahOf(data);
  const ba = S.hl && S.hl[0] === bs ? S.hl[1] : firstAyah((S.pd || [data]).find(d => d.l.some(L => L.k && L.k.some(w => w.s === bs))) || data, bs);
  if (+$('#bn-surah').value !== bs || !$('#bn-ayah').options.length) fillAyahs(bs);
  $('#bn-ayah').value = ba;
  $('#bn-surah').value = bs;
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

/* ---------- شريط التنقل السفلي ---------- */
async function loadAyat() {
  if (!AYAT) AYAT = fetch('data/ayat.json').then(r => r.json()).catch(() => null);
  return AYAT;
}
function fillAyahs(s, sel) {
  const n = META.surahs[s - 1].ayat[6];
  $('#bn-ayah').innerHTML = Array.from({length: n}, (_, i) => `<option value="${i + 1}">${ar(i + 1)}</option>`).join('');
  if (sel) $('#bn-ayah').value = sel;
}
function syncNav() {
  const r = $('#bn-range'); r.max = META.layouts[S.lay].pages; r.value = S.page;
  $('#bn-page').textContent = ar(S.page);
}
async function goAyah(s, a) {
  const A = await loadAyat();
  const p = A && A[S.lay][s - 1][a - 1];
  S.hl = [s, a]; S.ns = s;
  go(p || META.layouts[S.lay].surah_start[s]);
}
// تحميل مسبق لصفحة السورة وخطها حين يقترب المؤشر أو الإصبع من صفّها، فيكون الدخول فوريًّا
function warm(p) { if (!p) return; getPage(S.lay, p); if (S.rw === 1) pageFont(S.lay, p); }

/* ---------- الوقف والابتداء ---------- */
// علامات الوقف كما ترمّزها خطوط المجمع (تطابق MADINA وHABTI في scripts/build_waqf.py)
const WQ_MAD = [['ۘ', 'م'], ['ۙ', 'لا'], ['ۚ', 'ج'], ['ۖ', 'صلى'], ['ۗ', 'قلى'], ['ۛ', '∴']];
const WQ_HAB = {2: 'ۖ', 5: '࣌'};
const WQ_NAME = {'م': 'وقف لازم', 'لا': 'وقف ممنوع', 'ج': 'وقف جائز مستوي الطرفين', 'صلى': 'جائز والوصل أولى', 'قلى': 'جائز والوقف أولى',
  '∴': 'تعانق الوقف', 'صه': 'وقف الهبطي', '۝': 'رأس آية'};
const WQ_STOP = new Set(['م', 'ج', 'صلى', 'قلى', '∴', 'صه', '۝']);
function loadWq() {
  if (!WQP) WQP = fetch('data/waqf.json').then(r => r.json()).then(d => { WQ = d; WQ.bk = {}; d.books.forEach(b => WQ.bk[b.key] = b); return d; }).catch(() => null);
  return WQP;
}
// علامات الوقف في الكلمة في مصحف رواية ما، ومعها رأس الآية على عدّ ذلك المصحف
function wqMarks(w, rw) {
  const t = textOf(w, rw);
  if (t == null) return null;
  const m = rw in WQ_HAB ? (t.includes(WQ_HAB[rw]) ? ['صه'] : []) : WQ_MAD.filter(([c]) => t.includes(c)).map(x => x[1]);
  if (w.e && w.e[RW[rw].count]) m.push('۝');
  return m;
}
const wqLabel = m => m == null ? '—' : m.length ? m.map(x => `<b class="wqm">${esc(x)}</b> <span class="muted">${esc(WQ_NAME[x] || '')}</span>`).join('، ') : '<span class="muted">لا علامة</span>';
function wqHtml(w) {
  const any = E0 => E0 || META.riwayat.some(r => (wqMarks(w, r.id) || []).some(x => WQ_STOP.has(x)));
  let h = `<h3>الوقف والابتداء</h3><p class="wqs">${any(WQ && WQ.w[w.i]) ? 'في هذه الكلمة وقف في بعض المصاحف أو الكتب:' : '<b>لا وقف هنا</b> في المصاحف السبعة.'}</p><table class="rw wq">`;
  const cats = {};
  for (const r of META.riwayat) {
    const m = wqMarks(w, r.id);
    if (m != null) (cats[m.some(x => WQ_STOP.has(x)) ? 's' : 'n'] ||= []).push(r.name);
    h += `<tr class="${r.id === S.rw ? 'cur' : ''}"><td>${esc(r.name)}</td><td>${wqLabel(m)}</td></tr>`;
  }
  h += `</table>`;
  // الوقف على رأس الآية في كل عدّ (المدني الأول والأخير والمكي والدمشقي والبصري والكوفي)
  const ends = META.count_systems.filter(c => w.e && w.e[c.id]), notE = META.count_systems.filter(c => !(w.e && w.e[c.id]));
  if (ends.length) h += `<p class="wqc"><b>رأس آية</b> يُوقف عليه في ${ends.length === META.count_systems.length ? 'الأعداد كلها' : `${ends.map(c => c.name).join('، ')}، وليس رأس آية في ${notE.map(c => c.name).join('، ')}`}.</p>`;
  if (cats.s && cats.n) h += `<div class="callout" style="border-color:var(--wq)"><b>خلاف بين المصاحف:</b> يُوقف هنا في مصاحف ${cats.s.join('، ')}، ولا علامة وقف في مصاحف ${cats.n.join('، ')}.</div>`;
  const E = WQ && WQ.w[w.i];
  if (E) {
    const g = {};
    for (const e of E) (g[e.g] ||= []).push(WQ.bk[e.b].short);
    h += `<div class="wqb">`;
    for (const e of E) {
      const b = WQ.bk[e.b];
      h += `<div class="wqe"><div class="wqe-h"><span class="tag ${/قبيح|لا يوقف|غير جائز|^لا$/.test(e.g) ? 'r' : 'g'}">${esc(e.g)}</span> <b>${esc(b.author)}</b>${b.death ? ` <span class="muted">(ت ${ar(b.death)}هـ)</span>` : ''}</div>
        <p>«${esc(e.q)}»</p>${e.n ? `<p class="muted">${esc(e.n)}</p>` : ''}<cite>${esc(b.title)}، ${esc(e.l)}</cite></div>`;
    }
    h += `</div>`;
    if (Object.keys(g).length > 1) h += `<div class="callout" style="border-color:var(--wq)"><b>خلاف بين الكتب:</b> ${Object.entries(g).map(([k, v]) => `«${esc(k)}» عند ${v.join('، ')}`).join('؛ و')}.</div>`;
  }
  h += `<p class="muted"><a href="waqf.html">قسم الوقف والابتداء</a>: مصادره ومواضع الخلاف كلها.</p>`;
  return h;
}

/* ---------- شواهد الخلاف من المتون ---------- */
const MATN_ID = {nz: 'nazima', fr: 'faraid', aq: 'aqila', dh: 'dhayl'};
function loadShw() {
  if (!SHWP) SHWP = fetch('data/shawahid.json').then(r => r.json()).then(d => (SHW = d)).catch(() => null);
  return SHWP;
}
function shwVerses(k, ns) {
  return ns.map(n => { const v = SHW.v[k][n]; return v ? `<a class="bt" href="mutun.html#${MATN_ID[k]}/v${n}" target="_blank" rel="noopener"><span class="n">${ar(n)}</span><span class="h1">${esc(v[0])}</span><span class="h2">${esc(v[1])}</span></a>` : ''; }).join('');
}
function shwSrc(k, ns) {
  const m = SHW.src[k], sec = SHW.v[k][ns[0]] && SHW.v[k][ns[0]][2];
  return `<cite>${esc(m.t)}، ${esc(m.by)}${sec ? ` · ${esc(sec)}` : ''}</cite>`;
}
function shwHtml(list) {   // list: [[key, verseNumbers, whole-section?]]
  const parts = list.filter(x => x[1] && x[1].length).map(([k, ns, all]) => all
    ? `<details class="shw-all"><summary>لم يُذكر لفظها صريحًا في ${esc(SHW.src[k].t)}؛ أبيات الباب (${ar(ns.length)})</summary>${shwVerses(k, ns)}${shwSrc(k, ns)}</details>`
    : `<div class="shw-m">${shwVerses(k, ns)}${shwSrc(k, ns)}</div>`);
  return parts.length ? `<div class="shw"><div class="shw-h">شواهد الخلاف من المتون</div>${parts.join('')}</div>` : '';
}
const rng = r => r ? Array.from({length: r[1] - r[0] + 1}, (_, i) => r[0] + i) : null;

/* ---------- لوحة الكلمة ---------- */
function showWord(id) {
  const w = toks.get(id); if (!w) return;
  if (!SHW && (w.d || w.r)) loadShw().then(d => { if (d && S.sel === id) showWord(id); });
  if (!WQ) loadWq().then(d => { if (d && S.sel === id) showWord(id); });
  S.sel = id;
  document.querySelectorAll('.w.on').forEach(e => e.classList.remove('on'));
  document.querySelectorAll(`.w[data-i="${id}"]`).forEach(e => e.classList.add('on'));
  const sur = META.surahs[w.s - 1], ku = w.a[META.count_systems.findIndex(c => c.id === 6)];
  const big = w.h || textOf(w, S.rw) || Object.values(w.t || {}).find(Boolean);
  let h = `<h2>سورة ${esc(sur.name)}</h2><p class="loc">${w.bas ? 'البسملة' : `الآية ${ar(ku)} في العدّ الكوفي`}</p>
    <div class="big" style="font-family:'rw-${RW[S.rw].font}'">${esc(textOf(w, S.rw) || big)}</div>`;

  // الوقف والابتداء: أول ما في اللوحة، ليُعرف بضغطة هل يُوقف هنا
  h += wqHtml(w);

  // علامات الضبط في الكلمة (نص حفص)
  if (DABT && w.h) {
    const seen = DABT.dabt.concat(DABT.waqf).filter(m => m.c && !m.nomatch && (!m.in || w.h.includes(m.in)) && m.c.split(' ').some(ch => w.h.includes(ch)));
    if (seen.length) h += `<h3>علامات الضبط فيها</h3><ul class="dl">${seen.map(m => `<li><b>${esc(m.name)}</b>: ${esc(m.text)}</li>`).join('')}</ul>`;
  }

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
    if (SHW && SHW.rasm[w.i]) h += shwHtml([['aq', SHW.rasm[w.i]]]);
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
    const e = SHW && SHW.count[w.i];
    if (e) h += shwHtml([['nz', e.nz || rng(e.nza), !e.nz], ['fr', e.fr || rng(e.fra), !e.fr]]);
  }

  // التحزيب
  if (w.v) {
    h += `<h3>التحزيب في المصاحف</h3><div class="cnt">`;
    for (const sch of META.schemes) {
      const k = w.v[sch.id];
      h += `<i style="background:var(--s${sch.id})"></i><span>${esc(schemeShort(sch))}</span><b style="font-family:var(--ui);font-size:13px">${k ? esc(divLabel(sch.id, k)) : '<span class="muted">لا يبدأ هنا قسم</span>'}</b>`;
    }
    h += `</div>`;
    if (divDiff(w)) h += `<div class="callout" style="border-color:var(--dabt)"><b>موضع خلاف في التحزيب:</b> بعض المصاحف يبدأ هنا قسمًا وبعضها لا.</div>`;
    else if (w.f && META.schemes.some(sch => !w.v[sch.id])) h += `<p class="muted">أول سورة: أثمان أوائل السور ناقصة من ملفات المغاربة، فلا يُحكم هنا بخلاف.</p>`;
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

/* ---------- البحث ---------- */
// يطابق norm في scripts/build_search.py
const norm = t => t.replace(/[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640\u08f0-\u08f3۞۩0-9٠-٩]/g, '')
  .replace(/[أإآٱ]/g, 'ا').replace(/ى/g, 'ي').replace(/ة/g, 'ه').replace(/\s+/g, ' ').trim();
function loadSearch() {
  if (!SRCH) SRCH = fetch('data/search.json').then(r => r.json());
  return SRCH;
}
async function search(q) {
  const nq = norm(q), out = $('#search-r'), st = $('#search-s');
  if (nq.length < 2) { out.innerHTML = ''; st.textContent = 'اكتب حرفين على الأقل.'; return; }
  st.textContent = 'جارٍ البحث…';
  const D = await loadSearch();
  if (nq !== norm($('#search-q').value)) return;   // كتب المستخدم شيئًا أحدث
  const hits = D.filter(r => r[5].includes(nq) || (r[6] && r[6].includes(nq)));
  st.textContent = hits.length ? `${ar(hits.length)} آية${hits.length > 200 ? '، تظهر أول ٢٠٠ منها' : ''}.` : 'لا نتائج. جرّب كتابة الكلمة بالرسم أو بالإملاء.';
  out.innerHTML = hits.slice(0, 200).map(r => `<li><button type="button" data-s="${r[0]}" data-a="${r[1]}" data-p2="${r[2]}" data-p1="${r[3]}">
    <span class="ref">${esc(META.surahs[r[0] - 1].name)} ${ar(r[1])} · ص ${ar(S.lay === 'v2' ? r[2] : r[3])}</span>
    <span class="qt" style="font-family:'rw-hafs'">${esc(r[4])}</span></button></li>`).join('');
}

/* ---------- علامات الضبط ---------- */
async function loadDabt() {
  if (!DABT) DABT = await fetch('data/dabt.json').then(r => r.json()).catch(() => null);
  return DABT;
}
function dabtRow(m) {
  const g = m.c ? m.c.split(' ').map(ch => '۝۞۩'.includes(ch) ? ch : 'ـ' + ch).join('  ') : '—';
  const ex = m.ex ? `<div class="ex"><span class="qt" style="font-family:'rw-hafs'">${esc(m.ex[0])}</span><small>${esc(m.ex[1])}</small></div>` : '';
  return `<tr><td class="mk-g" style="font-family:'rw-hafs'">${esc(g)}</td><td><b>${esc(m.name)}</b>${m.qayd ? ` <span class="muted">(${esc(m.qayd)})</span>` : ''}<p>«${esc(m.text)}» <span class="muted">${esc(m.loc)}</span></p>${ex}</td></tr>`;
}
let HSN = null;
function hsnCard(m) {
  const q = (lbl, t, cls) => t ? `<div class="${cls}"><b>${lbl}</b><p>«${esc(t)}»</p></div>` : '';
  const tag = m.sharq || m.gharb ? ' <span class="tag r">مختلف</span>' : ' <span class="tag g">متفق</span>';
  return `<details class="hs"><summary>${esc(m.name)}${m.nass ? '' : tag}</summary>
    ${q('محل الاتفاق', m.ittifaq, 'hs-i')}${q('النص', m.nass, 'hs-i')}
    ${m.sharq || m.gharb ? `<div class="hs-g">${q('المشارقة', m.sharq, 'hs-s')}${q('المغاربة', m.gharb, 'hs-m')}</div>` : ''}
    ${m.wajh_sharq || m.wajh_gharb ? `<div class="hs-g">${q('توجيه المشارقة', m.wajh_sharq, 'hs-s')}${q('توجيه المغاربة', m.wajh_gharb, 'hs-m')}</div>` : ''}
    ${q('التوجيه', m.wajh, 'hs-i')}<p class="muted">${esc(m.loc)}</p>${SHW && SHW.dabt[m.name] ? shwHtml([['dh', SHW.dabt[m.name]]]) : ''}</details>`;
}
function hsnHtml(H) {
  let html = `<p>${esc(H.intro)}</p><p class="muted">المصدر: ${esc(H.book)}، ${esc(H.author)}، ${esc(H.parts)}.</p>`;
  let topic = '';
  for (const m of H.items) {
    if (m.topic !== topic) { topic = m.topic; html += `<h3>${esc(topic)}</h3>`; }
    html += hsnCard(m);
  }
  return html;
}
async function showDabt(tab) {
  const box = $('#dabt');
  box.hidden = false;
  tab = (typeof tab === 'string' && tab) || box.dataset.tab || 'hafs';
  box.dataset.tab = tab;
  const tabs = `<div class="dtabs"><button type="button" data-dtab="hafs" aria-pressed="${tab === 'hafs'}">مصحف المدينة (حفص)</button><button type="button" data-dtab="hsn" aria-pressed="${tab === 'hsn'}">المشارقة والمغاربة</button></div>`;
  let body;
  if (tab === 'hsn') {
    if (!HSN) HSN = await fetch('data/dabt_hasanin.json').then(r => r.json()).catch(() => null);
    await loadShw();
    body = HSN ? hsnHtml(HSN) : '<p class="muted">تعذّر التحميل.</p>';
  } else {
    const D = await loadDabt();
    body = !D ? '<p class="muted">تعذّر التحميل.</p>' : `<p>${esc(D.intro)}</p><p class="muted">المصدر: ${esc(D.book)}، ${esc(D.author)}.</p>
    <h3>اصطلاحات الضبط</h3><table class="dt">${D.dabt.map(dabtRow).join('')}</table>
    <h3>علامات الوقف</h3><table class="dt">${D.waqf.map(dabtRow).join('')}</table>
    <p class="muted">للفروق بين ضبط المصاحف المشرقية والمغربية (ورش وقالون) انظر تبويب «المشارقة والمغاربة».</p>`;
  }
  const out = $('#dabt-b');
  out.innerHTML = tabs + body;
  out.querySelectorAll('[data-dtab]').forEach(b => { b.onclick = () => showDabt(b.dataset.dtab); });
}

/* ---------- البدء ---------- */
function readHash() {
  const m = location.hash.match(/^#(v[12])\/(\d+)(?:\/(\d+))?(?:\/w(\d+))?/);
  if (m) { S.lay = m[1]; S.page = +m[2]; if (m[3] && RW[+m[3]]) S.rw = +m[3]; if (m[4]) S.pend = +m[4]; return true; }
  return false;
}
async function init() {
  const t = store.get('theme'); if (t) document.documentElement.dataset.theme = t;
  drawLogo();
  META = await fetch('data/meta.json').then(r => r.json());
  META.riwayat.forEach(r => RW[r.id] = r);
  META.count_systems.forEach(c => CSI[c.id] = c);
  KI = META.count_systems.findIndex(c => c.id === 6);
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
  $('#surah').onchange = e => { S.ns = +e.target.value; go(META.layouts[S.lay].surah_start[e.target.value]); };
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
  $('#btn-dabt').onclick = showDabt;
  $('#btn-search').onclick = () => { $('#search').hidden = false; $('#search-q').focus(); loadSearch(); };
  let sqt; $('#search-q').addEventListener('input', e => { clearTimeout(sqt); sqt = setTimeout(() => search(e.target.value), 180); });
  $('#search-f').onsubmit = e => { e.preventDefault(); search($('#search-q').value); };
  $('#search-r').addEventListener('click', e => {
    const b = e.target.closest('button[data-s]'); if (!b) return;
    S.hl = [+b.dataset.s, +b.dataset.a]; $('#search').hidden = true;
    go(+(S.lay === 'v2' ? b.dataset.p2 : b.dataset.p1));
  });
  $('#btn-about').onclick = () => { $('#about').hidden = false; };
  document.querySelectorAll('.drawer').forEach(d => d.addEventListener('click', e => {
    if (e.target === d || e.target.closest('[data-close]')) d.hidden = true;
  }));
  $('#index-table').addEventListener('pointerover', e => {
    const tr = e.target.closest('tr[data-s]'); if (tr) warm(META.layouts[S.lay].surah_start[tr.dataset.s]);
  });
  $('#index-table').addEventListener('pointerdown', e => {
    const tr = e.target.closest('tr[data-s]'); if (tr) warm(META.layouts[S.lay].surah_start[tr.dataset.s]);
  });
  $('#bn-surah').innerHTML = $('#surah').innerHTML;
  $('#bn-surah').onchange = e => { fillAyahs(+e.target.value, 1); goAyah(+e.target.value, 1); };
  $('#bn-ayah').onchange = e => goAyah(+$('#bn-surah').value, +e.target.value);
  $('#bn-prev').onclick = () => go(S.page - step());
  $('#bn-next').onclick = () => go(S.page + step());
  $('#bn-range').oninput = e => { $('#bn-page').textContent = ar(+e.target.value); warm(+e.target.value); };
  $('#bn-range').onchange = e => go(+e.target.value);
  $('#index-table').addEventListener('click', e => {
    const tr = e.target.closest('tr[data-s]'); if (!tr) return;
    $('#index').hidden = true; S.ns = +tr.dataset.s; go(META.layouts[S.lay].surah_start[tr.dataset.s]);
  });
  $('#panel-x').onclick = closePanel;
  $('#spread').addEventListener('click', e => { const w = e.target.closest('.w,.kd'); if (w) showWord(+w.dataset.i); });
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
  // ما لا يلزم للصفحة الأولى يُحمَّل بعد ظهورها
  const idle = window.requestIdleCallback || (f => setTimeout(f, 1500));
  idle(() => { loadDabt(); loadAyat(); loadSearch(); loadShw(); loadWq(); });
}
init();
