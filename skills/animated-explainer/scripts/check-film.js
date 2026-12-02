#!/usr/bin/env node
/**
 * check-film — sweep a whole canvas film through its seek hook and report what a machine
 * can see, so the review of frames is spent on composition, not on finding dead stretches.
 *
 *   node check-film.js film.html
 *   node check-film.js film.html --film paired --step 0.5 --hold 6
 *   node check-film.js http://localhost:3000/about --canvas "#cvF"
 *
 * Reports:
 *   SEEK      seek() does not paint synchronously. The browser and shoot-beats hide this;
 *             export-film.js does not — it captures stale frames (a ~2.5fps slideshow).
 *   EMPTY     stretches where almost nothing is drawn (dead air between two acts whose fade
 *             windows do not overlap, a scene that never faded in).
 *   STILL     stretches where the picture barely changes for --hold seconds or more.
 *
 * It measures the canvas pixels, downscaled, every --step seconds. It cannot judge layout:
 * collisions, clipped labels and bad framing still need shoot-beats and a pair of eyes.
 * Exit code 1 if anything is reported.
 *
 * Requires: playwright resolvable from cwd, $PLAYWRIGHT_DIR, or next to this script.
 */
function loadPlaywright() {
  const bases = [process.cwd(), process.env.PLAYWRIGHT_DIR, __dirname].filter(Boolean);
  for (const base of bases) {
    try { return require(require.resolve("playwright", { paths: [base] })); } catch {}
  }
  console.error("playwright not found. `npm i playwright` in your cwd, or set PLAYWRIGHT_DIR=/path/to/repo-with-playwright.");
  process.exit(1);
}
const { chromium } = loadPlaywright();
const fs = require("fs");
const path = require("path");

const [, , target, ...rest] = process.argv;
if (!target) {
  console.error(`usage: check-film.js <film.html|url> [options]
  --film ID       key in window.__films (default: the first one)
  --canvas SEL    canvas selector (default "canvas")
  --step S        seconds between samples (default 0.5)
  --hold S        report a still picture after this many seconds (default 6)
  --empty S       report a near-empty frame after this many seconds (default 1.5)
  --from S / --to S   sweep only part of the film`);
  process.exit(1);
}
const arg = (flag, dflt) => { const i = rest.indexOf(flag); return i >= 0 ? rest[i + 1] : dflt; };
const FILM_ID = arg("--film", null);
const CANVAS = arg("--canvas", "canvas");
const STEP = Number(arg("--step", 0.5));
const HOLD = Number(arg("--hold", 6));
const EMPTY = Number(arg("--empty", 1.5));
const FROM = Number(arg("--from", 0));
const TO_RAW = arg("--to", null);

const fmt = (s) => `${Math.floor(s / 60)}:${(s % 60).toFixed(1).padStart(4, "0")}`;

(async () => {
  let url = target;
  if (!/^https?:/.test(target)) {
    const body = fs.readFileSync(target, "utf8");
    const html = /<html|<!doctype/i.test(body)
      ? body
      : `<!doctype html><html><head><meta charset="utf-8"><style>*{margin:0;padding:0;box-sizing:border-box}</style></head><body>${body}</body></html>`;
    const tmp = path.resolve(path.dirname(target), ".check-preview.html");
    fs.writeFileSync(tmp, html);
    url = "file://" + tmp;
  }

  const browser = await chromium.launch();
  const pg = await browser.newPage({ viewport: { width: 1400, height: 1000 }, deviceScaleFactor: 1, reducedMotion: "reduce" });
  const errs = [];
  pg.on("pageerror", (e) => errs.push("PAGEERROR: " + e.message));
  pg.on("console", (m) => { if (m.type() === "error") errs.push("CONSOLE: " + m.text()); });

  await pg.goto(url, { waitUntil: "networkidle" });
  await pg.waitForFunction(() => window.__films && Object.keys(window.__films).length > 0, null, { timeout: 10000 })
    .catch(() => { console.error("window.__films not found — the film must expose the seek() hook (see the skill's mount engine)."); process.exit(1); });
  await pg.waitForTimeout(500);

  const res = await pg.evaluate(async ({ sel, filmId, step, from, toRaw }) => {
    const cv = document.querySelector(sel);
    if (!cv) return { error: `canvas "${sel}" not found` };
    const key = filmId || Object.keys(window.__films)[0];
    const film = window.__films[key];
    if (!film || typeof film.seek !== "function") return { error: `window.__films.${key} has no seek()` };
    const end = toRaw != null ? Number(toRaw) : Number(film.end ?? film.duration);
    if (!(end > from)) return { error: `no usable end time (film.end = ${film.end}); pass --to` };

    const SW = 320, SH = Math.max(1, Math.round(SW * cv.height / cv.width));
    const small = document.createElement("canvas"); small.width = SW; small.height = SH;
    const sx = small.getContext("2d", { willReadFrequently: true });
    const grab = () => {
      sx.clearRect(0, 0, SW, SH); sx.drawImage(cv, 0, 0, SW, SH);
      const d = sx.getImageData(0, 0, SW, SH).data, lum = new Uint8Array(SW * SH);
      for (let i = 0, j = 0; i < d.length; i += 4, j++) lum[j] = (d[i] * 54 + d[i + 1] * 183 + d[i + 2] * 19) >> 8;
      return lum;
    };
    const raf = () => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
    const differ = (a, b) => { let n = 0; for (let i = 0; i < a.length; i++) if (Math.abs(a[i] - b[i]) > 6) n++; return n; };

    // 1. Does seek() paint before it returns? Jump between distant times and compare the
    //    canvas straight after the call with the canvas two animation frames later.
    let stale = 0, probes = 0;
    for (let k = 1; k <= 8; k++) {
      const t = from + (end - from) * (k % 2 ? k / 9 : 1 - k / 9);
      film.seek(t); const now = grab(); await raf(); const later = grab();
      probes++; if (differ(now, later) > now.length * 0.002) stale++;
    }
    const asyncSeek = stale >= 2;

    // 2. The sweep.
    const out = []; let prev = null;
    for (let t = from; t <= end + 1e-6; t += step) {
      film.seek(t); if (asyncSeek) await raf();
      const lum = grab();
      const hist = new Uint32Array(256); for (let i = 0; i < lum.length; i++) hist[lum[i]]++;
      let mode = 0; for (let v = 1; v < 256; v++) if (hist[v] > hist[mode]) mode = v;
      let ink = 0; for (let i = 0; i < lum.length; i++) if (Math.abs(lum[i] - mode) > 14) ink++;
      let diff = 0; if (prev) { for (let i = 0; i < lum.length; i++) diff += Math.abs(lum[i] - prev[i]); diff /= lum.length; }
      out.push([Math.round(t * 100) / 100, ink / lum.length, prev ? diff : null]);
      prev = lum;
    }
    return { key, end, asyncSeek, stale, probes, samples: out, w: cv.width, h: cv.height };
  }, { sel: CANVAS, filmId: FILM_ID, step: STEP, from: FROM, toRaw: TO_RAW });

  await browser.close();
  if (res.error) { console.error(res.error); process.exit(1); }

  const issues = [];
  if (res.asyncSeek) {
    issues.push(`SEEK   seek() does not paint synchronously (${res.stale} of ${res.probes} jumps showed the old frame until the next animation frame).\n` +
      "       export-film.js will capture stale frames. Make seek(t) call draw() itself before returning.");
  }
  // runs of near-empty frames, and runs of unchanged picture
  const runs = (test) => {
    const found = []; let start = null, last = null;
    for (const s of res.samples) {
      if (test(s)) { if (start === null) start = s[0]; last = s[0]; }
      else if (start !== null) { found.push([start, last]); start = null; }
    }
    if (start !== null) found.push([start, last]);
    return found;
  };
  const filmEnd = res.samples[res.samples.length - 1][0];
  for (const [a, b] of runs((s) => s[1] < 0.004)) {
    if (b - a + STEP >= EMPTY) {
      const where = a <= FROM + STEP ? " (opening — fine if it is a deliberate fade-in)" : b >= filmEnd - STEP ? " (ending — fine if it is a deliberate fade-out)" : "";
      issues.push(`EMPTY  ${fmt(a)}-${fmt(b)}  almost nothing on screen for ${(b - a + STEP).toFixed(1)}s${where}`);
    }
  }
  // unchanged = mean luminance change per second below ~0.3 of 255
  for (const [a, b] of runs((s) => s[2] !== null && s[2] / STEP < 0.3)) {
    if (b - a + STEP >= HOLD) issues.push(`STILL  ${fmt(a - STEP)}-${fmt(b)}  picture barely changes for ${(b - a + STEP).toFixed(0)}s — add a move or a build, or confirm the hold is meant`);
  }

  console.log(`film "${res.key}"  ${fmt(FROM)}-${fmt(res.end)}  canvas ${res.w}x${res.h}  ${res.samples.length} samples every ${STEP}s`);
  if (errs.length) { console.log("\n" + errs.join("\n")); }
  if (!issues.length && !errs.length) { console.log("clean: seek paints synchronously, no empty stretches, no long stills"); process.exit(0); }
  console.log(issues.length ? "\n" + issues.join("\n") : "");
  process.exit(1);
})();
