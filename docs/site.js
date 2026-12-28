// The film at the top of the page. It is rendered by film/film.py, which also writes film.json: the chapters
// (f: frame a chapter opens on, to: frame it ends on, hold: how many screen heights it lasts) and where the
// TV and the phone are in each frame. The same file is in ps1-link, sc64-link, saroo-link and gba-link.
const html = document.documentElement, $ = (s, e = document) => e.querySelector(s), $$ = (s, e = document) => [...e.querySelectorAll(s)];
const says = (key, english) => (window.TEXTS || {})[key] || english;
const label = () => $('#theme').setAttribute('aria-label', html.dataset.theme === 'dark' ? says('theme_light_aria', 'Switch to the light theme') : says('theme_dark_aria', 'Switch to the dark theme'));
$('#theme').onclick = () => { html.dataset.theme = html.dataset.theme === 'dark' ? 'light' : 'dark'; label(); try { localStorage.theme = html.dataset.theme; } catch { /* private window */ } };
const menu = (on) => { $('#menu').dataset.open = on; $('#open').setAttribute('aria-expanded', on); };
$('#open').onclick = () => menu($('#menu').dataset.open !== 'true');
$('#menu').onclick = (e) => e.target.closest('a') && menu(false);

if (!$('.story')) await new Promise(() => {});   // a small page: no film, and nothing below runs
const film = await (await fetch('film.json')).json();
const LAST = film.last, CHAPTERS = film.chapters, HERO = CHAPTERS[0].f, TRAVEL = 1;   // TRAVEL: screen heights between one chapter and the next

const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const ease = (x) => x * x * (3 - 2 * x);
const STOPS = CHAPTERS.reduce((l, c, i) => { const a = i ? l[i - 1][1] + TRAVEL : 0; return [...l, [a, a + c.hold]]; }, []);
const LENGTH = STOPS.at(-1)[1];
const BANDS = STOPS.map(([a], i) => (i === 0 ? 0 : i === 1 ? 0.94 : a));
const bandAt = (v, y) => BANDS.reduce((now, top, i) => (v + y >= top ? i : now), 0);
const progress = (i, v) => clamp((v - STOPS[i][0] + 0.35) / (CHAPTERS[i].hold + 0.3));
function frameAt(v) {
  for (let i = 0; i < CHAPTERS.length; i++) {
    const c = CHAPTERS[i], [a, b] = STOPS[i], out = c.to ?? c.f, next = STOPS[i + 1];
    if (v <= b) return c.f + (out - c.f) * clamp((v - a) / (b - a));
    if (next && v < next[0]) return out + (CHAPTERS[i + 1].f - out) * ((v - b) / (next[0] - b));
  }
  return LAST;
}
/** on a phone each chapter comes as close as its things allow */
function zoom(f) {
  for (let i = 0; i < CHAPTERS.length; i++) {
    const c = CHAPTERS[i], n = CHAPTERS[i + 1], out = c.to ?? c.f;
    if (f <= out || !n) return c.zoom;
    if (f < n.f) return c.zoom + (n.zoom - c.zoom) * ease((f - out) / (n.f - out));
  }
}

const el = $('.story'), stage = $('.stage'), box = $('.film'), cv = $('canvas', box), ctx = cv.getContext('2d'), chapters = CHAPTERS.map((c) => $(`[data-chapter="${c.id}"]`));
const planes = Object.entries(film.screens).map(([id, s]) => ({ ...s, e: $(`[data-plane="${id}"]`) }));
for (const p of planes) { p.e.style.width = `${p.w}px`; p.e.style.height = `${p.h}px`; }
el.style.height = `${(LENGTH + 1) * 100}vh`;
stage.insertAdjacentHTML('beforebegin', CHAPTERS.map((c, i) => `<div class="band" data-band="${c.id}" style="top:${BANDS[i] * 100}vh;height:${((BANDS[i + 1] ?? LENGTH + 1) - BANDS[i]) * 100}vh"></div>${i ? `<span id="film-${c.id}" class="story-anchor" style="top:${(STOPS[i][0] + 0.05) * 100}vh"></span>` : ''}`).join(''));
$('.rail').innerHTML = CHAPTERS.slice(1).map((c) => `<a href="#film-${c.id}" style="flex-grow:${c.hold}"><i></i></a>`).join('');
const rail = $$('.rail a'), marks = $$('.rail i');
const names = () => { label(); rail.forEach((a, i) => a.setAttribute('aria-label', $('h2', chapters[i + 1]).textContent)); };
addEventListener('texts', names); names();
if (location.hash.length > 1) document.getElementById(location.hash.slice(1))?.scrollIntoView({ behavior: 'instant' });   // the film had no height when the page opened

const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
const small = Math.min(innerWidth, innerHeight) * devicePixelRatio < 1000 || innerWidth < 700, px = small ? 720 : 1280;
cv.width = cv.height = px;

let raf = 0, vw = 0, vh = 0, size = 0, drawn = -1, last = 0, pose = 0, clock = 0;
const past = () => -el.getBoundingClientRect().top / (el.offsetHeight / (LENGTH + 1));
const scrolled = () => clamp(past(), 0, LENGTH);
let intro = calm || scrolled() > 0.1 ? -1 : 0;   // -1: over
let at = scrolled(), cur = intro < 0 ? frameAt(at) : 0;

// ---- loading: the opening first, then one frame in ten, then the rest ----
// there are two films: the black case for the light theme, the white one for the dark theme
const colour = () => (html.dataset.theme === 'dark' ? 'white' : 'black'), reels = { black: { blobs: [] }, white: { blobs: [] } };
const url = (c, name) => `film/${c}/${small ? 'sm' : 'lg'}/${name}.webp`;
let shown = colour(), { blobs } = reels[shown], stale = false;
const maps = new Map(), busy = new Set();
const range = (n, f) => Array.from({ length: n }, (_, i) => f(i));
let queue = [...new Set(calm ? CHAPTERS.flatMap((c) => [c.f, c.to ?? c.f]) : [...range(HERO + 1, (i) => (intro < 0 ? Math.round(cur) : i)), ...range(LAST / 10 + 1, (i) => i * 10), ...range(LAST + 1, (i) => i)])];
async function pull() {
  while (queue.length) {
    const f = queue.shift(), mine = blobs;
    try { const r = await fetch(url(shown, String(f).padStart(4, '0'))); if (r.ok) mine[f] = await r.blob(); } catch { /* the nearest frame stands in */ }
    wake();
  }
}
const nearest = (f, has) => { for (let d = 0; d <= LAST; d++) { if (has(f - d)) return f - d; if (has(f + d)) return f + d; } return -1; };
// only the frames around the current one stay decoded
function decode(f, dir) {
  const near = nearest(f, (i) => !!blobs[i]), want = [near, ...range(10, (d) => f + (d + 1) * dir), ...range(4, (d) => f - (d + 1) * dir)];
  for (const i of want) {
    if (!blobs[i] || maps.has(i) || busy.has(i) || busy.size > 5) continue;
    const mine = blobs;
    busy.add(i);
    createImageBitmap(mine[i]).then((b) => { if (mine === blobs) maps.set(i, b); else b.close(); }, () => { mine[i] = undefined; }).finally(() => { busy.delete(i); wake(); });
  }
  for (const [i, b] of maps) if (Math.abs(i - f) > 16 && i !== near && i !== drawn) { b.close(); maps.delete(i); }
}

/** the matrix3d that lays a screen on its TV or phone; null when it is not there or faces away */
function pin(p, f) {
  const m = p.m[f - p.from];
  if (!m) return null;
  const q = (x, y) => { const w = m[2] * x + m[5] * y + m[11]; return [(m[0] * x + m[3] * y + m[9]) / w, (m[1] * x + m[4] * y + m[10]) / w]; };
  const [o, r, d] = [q(0, 0), q(p.w, 0), q(0, p.h)];
  if ((r[0] - o[0]) * (d[1] - o[1]) - (r[1] - o[1]) * (d[0] - o[0]) < 0.002) return null;
  const col = (c) => [m[c * 3] * size, m[c * 3 + 1] * size, c === 2 ? 1 : 0, m[c * 3 + 2]];
  return `matrix3d(${[0, 1, 2, 3].flatMap(col).map((x) => +x.toFixed(7)).join()})`;
}

// wide: the stage stays on the right; phone: centred, and closer when there is nothing around the stand
function place(f) {
  const wide = vw > 820, hero = 1 - ease(clamp((f - 34) / 26));
  size = wide ? Math.min(vh * 0.98, vw * 0.64) : Math.min(vh * 0.74, vw * 1.7) * zoom(f);
  const cx = vw * (wide ? 0.665 + 0.02 * hero : 0.5), cy = vh * (wide ? 0.53 : 0.38 - 0.06 * hero), s = box.style, k = pose, w = clock;
  s.width = s.height = `${size}px`;
  s.transform = `translate3d(${cx - size / 2}px, ${cy - size / 2 + k * size * 0.006 * Math.sin(w * 1.25)}px, 0)` + (k ? ` perspective(${size * 1.6}px) rotateY(${k * 4 * Math.sin(w * 0.8)}deg) rotateX(${k * 1.4 * Math.sin(w * 1.05 + 1)}deg)` : '');
}

// the opening again, in two layers, so that each tile can move over the rest
const layers = (reel, c) => { if (!calm && !reel.img) Promise.all(['base', 'tiles'].map(async (n) => createImageBitmap(await (await fetch(url(c, n))).blob()))).then((l) => { [reel.base, reel.img] = l; wake(); }, () => { /* they stay still */ }); };
layers(reels[shown], shown);
function float() {
  const { base, img } = reels[shown], moving = pose && img;
  ctx.clearRect(0, 0, px, px); ctx.drawImage(moving ? base : maps.get(HERO), 0, 0, px, px);
  if (!moving) return;
  film.hero.forEach(([x, y, w, h], i) => {
    const c = clock + i * 1.6;
    ctx.save();
    ctx.translate((x + w / 2 + pose * 0.006 * Math.sin(c * 0.9)) * px, (y + h / 2 + pose * 0.014 * Math.sin(c * 1.5)) * px);
    ctx.rotate(pose * 0.06 * Math.sin(c * 1.1 + 1));
    ctx.drawImage(img, x * img.width, y * img.height, w * img.width, h * img.height, -w / 2 * px, -h / 2 * px, w * px, h * px);
    ctx.restore();
  });
}

// the HTML screens follow the frame on the canvas, so the two never come apart
function attach(f) {
  for (const p of planes) {
    const m = pin(p, f);
    p.e.style.visibility = m ? 'visible' : 'hidden';
    if (m) p.e.style.transform = m;
    p.e.style.setProperty('--f', calm ? CHAPTERS.find((c) => c.f === f)?.to ?? LAST : f);   // calm: what a chapter ends with
  }
}

function tick(now) {
  raf = 0;
  const dt = Math.min(64, now - (last || now - 16)); last = now;
  const v = scrolled(), wide = vw > 820;
  if (intro >= 0) {
    if (v > 0.1) intro = -1;
    else if (blobs[HERO] && blobs[Math.min(HERO, Math.ceil(cur) + 3)]) intro += dt / 2300;
    if (intro >= 1) intro = -1;
  }
  const ch = bandAt(v, 0.5);
  chapters.forEach((c, i) => {
    const away = v - clamp(v, STOPS[i][0], STOPS[i][1]), seen = 1 - clamp((Math.abs(away) - (wide ? 0.4 : 0.05)) / (wide ? 0.3 : 0.22));
    c.style.visibility = seen ? 'visible' : 'hidden'; c.style.opacity = seen;
    c.style.setProperty('--dy', `${-away * vh * (wide ? 1 : 0.35)}px`);
    const l = $$('.feats li', c), n = Math.min(l.length - 1, Math.floor(progress(i, v) * l.length));
    l.forEach((e, k) => { e.dataset.on = k === n; });
    if (i === ch) stage.dataset.step = Math.max(0, n);
  });
  marks.forEach((m, i) => { m.style.transform = `scaleY(${clamp((v - BANDS[i + 1] + 0.5) / (CHAPTERS[i + 1].hold + TRAVEL))})`; });
  const goal = calm ? STOPS[STOPS.reduce((best, [a], i) => (v >= a - TRAVEL / 2 ? i : best), 0)][0] : v, forward = goal >= at;
  // at rest on the opening the stand sways; it straightens up before the film moves
  const resting = !calm && intro < 0 && goal <= STOPS[0][1] && at <= STOPS[0][1];
  clock += dt / 1000;
  pose += ((resting ? 1 : 0) - pose) * (1 - Math.exp(-dt / (resting ? 900 : 90)));
  if (!resting && pose < 0.02) pose = 0;
  const wait = !resting && pose > 0.15 && at <= STOPS[0][1];
  at = calm ? goal : wait ? Math.min(goal, STOPS[0][1]) : at + (goal - at) * (1 - Math.exp(-dt / 110));
  if (Math.abs(goal - at) < 0.0005) at = goal;
  cur = intro >= 0 ? HERO * (1 - (1 - intro) ** 3) : frameAt(at);

  const f = Math.round(cur); decode(f, forward ? 1 : -1);
  const show = nearest(f, (i) => maps.has(i));
  if (show === HERO) { float(); drawn = show; }
  else if (show >= 0 && (show !== drawn || stale)) { ctx.clearRect(0, 0, px, px); ctx.drawImage(maps.get(show), 0, 0, px, px); drawn = show; }
  if (show >= 0) stale = false;
  place(cur);
  if (drawn >= 0) attach(drawn);
  stage.dataset.glow = [0, 1].every((y) => !CHAPTERS[bandAt(v, y)].dark);
  stage.dataset.ink = CHAPTERS[ch].dark ? 'light' : 'dark';
  const top = past() < LENGTH + 0.96 ? CHAPTERS[bandAt(v + Math.max(0, past() - LENGTH), 0.04)].id : '';
  if (top) html.dataset.band = top; else delete html.dataset.band;
  if (CHAPTERS.find((c) => c.id === top)?.dark || $('.closing').getBoundingClientRect().top < 34) html.dataset.scene = 'night'; else delete html.dataset.scene;
  if (intro >= 0 || pose || resting || at !== goal || (drawn !== f && busy.size)) wake(); else last = 0;
}
// the other film, starting with what is on the screen; the old picture stays until it arrives
function recolour() {
  if (colour() === shown) return;
  shown = colour(); ({ blobs } = reels[shown]); stale = true;
  for (const b of maps.values()) b.close();
  maps.clear();
  const f = Math.round(cur), far = (i) => Math.abs(i - f), all = calm ? CHAPTERS.flatMap((c) => [c.f, c.to ?? c.f]) : range(LAST + 1, (i) => i).sort((a, b) => (far(a) > 12) - (far(b) > 12) || (a % 10 > 0) - (b % 10 > 0) || far(a) - far(b)), idle = !queue.length;
  queue = [...new Set(all)].filter((i) => !blobs[i]);
  layers(reels[shown], shown);
  if (idle) range(8, pull);
  wake();
}
new MutationObserver(recolour).observe(html, { attributeFilter: ['data-theme'] });
function wake() { raf ||= requestAnimationFrame(tick); }
const measure = () => { vw = html.clientWidth; vh = innerHeight; wake(); };
addEventListener('scroll', wake, { passive: true });
addEventListener('resize', measure);
measure();
range(8, pull);
