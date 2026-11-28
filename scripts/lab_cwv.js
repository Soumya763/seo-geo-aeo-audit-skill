#!/usr/bin/env node
/* lab_cwv.js - laboratory Core Web Vitals measurement with Node Playwright (version 1.1.0).

   Produces LABORATORY data only. It is not field (real-user) data and must not be reported
   as CrUX or RUM. Conditions are fixed and written into the output so runs are repeatable.

   Usage:
     node lab_cwv.js --urls urls.txt --out lab.json [--profiles mobile,desktop] [--runs 3]
                     [--network none|slow4g] [--mobile-cpu-throttle 4] [--wait-ms 3000]
                     [--scroll 1] [--timeout-ms 45000] [--save-rendered DIR]
                     [--chromium PATH] [--no-sandbox 1]

   Exit codes: 0 ok, 2 bad arguments, 3 Playwright or Chromium not available.
*/
'use strict';
const fs = require('fs');
const path = require('path');

const VERSION = '1.1.0';
const GOOD = { lcp_ms: 2500, cls: 0.1 };
const POOR = { lcp_ms: 4000, cls: 0.25 };
const NETWORK_PRESETS = {
  none: null,
  // Lighthouse-style slow 4G preset, stated explicitly so the condition is repeatable.
  slow4g: { offline: false, latency: 150, downloadThroughput: (1.6 * 1024 * 1024) / 8, uploadThroughput: (750 * 1024) / 8 },
};

function parseArgs(argv) {
  const a = { urls: null, out: null, profiles: ['mobile', 'desktop'], runs: 3, network: 'none',
    mobileCpuThrottle: 4, waitMs: 3000, scroll: true, timeoutMs: 45000, saveRendered: null,
    chromium: process.env.CHROMIUM_PATH || null, noSandbox: true };
  for (let i = 2; i < argv.length; i++) {
    const k = argv[i], v = argv[i + 1];
    const need = () => { if (v === undefined) throw new Error(`missing value for ${k}`); i++; return v; };
    switch (k) {
      case '--urls': a.urls = need(); break;
      case '--out': a.out = need(); break;
      case '--profiles': a.profiles = need().split(',').map((x) => x.trim()); break;
      case '--runs': a.runs = parseInt(need(), 10); break;
      case '--network': a.network = need(); break;
      case '--mobile-cpu-throttle': a.mobileCpuThrottle = parseFloat(need()); break;
      case '--wait-ms': a.waitMs = parseInt(need(), 10); break;
      case '--scroll': a.scroll = need() === '1'; break;
      case '--timeout-ms': a.timeoutMs = parseInt(need(), 10); break;
      case '--save-rendered': a.saveRendered = need(); break;
      case '--chromium': a.chromium = need(); break;
      case '--no-sandbox': a.noSandbox = need() === '1'; break;
      default: throw new Error(`unknown argument ${k}`);
    }
  }
  if (!a.urls || !a.out) throw new Error('--urls and --out are required');
  if (!['none', 'slow4g'].includes(a.network)) throw new Error('--network must be none or slow4g');
  if (!Number.isInteger(a.runs) || a.runs < 1 || a.runs > 20) throw new Error('--runs must be 1..20');
  for (const p of a.profiles) if (!['mobile', 'desktop'].includes(p)) throw new Error(`unknown profile ${p}`);
  return a;
}

function median(xs) {
  const v = xs.filter((x) => typeof x === 'number' && isFinite(x)).sort((x, y) => x - y);
  if (!v.length) return null;
  const m = Math.floor(v.length / 2);
  return v.length % 2 ? v[m] : (v[m - 1] + v[m]) / 2;
}

function classify(lcpMedian, clsMedian) {
  if (lcpMedian === null || clsMedian === null) return 'not_measured';
  if (lcpMedian <= GOOD.lcp_ms && clsMedian <= GOOD.cls) return 'lab_good';
  if (lcpMedian <= POOR.lcp_ms && clsMedian <= POOR.cls) return 'lab_needs_improvement';
  return 'lab_poor';
}

const INIT = () => {
  window.__cwv = { lcp: null, lcpEl: null, cls: 0, longTaskMs: 0, lcpDone: false };
  new PerformanceObserver((list) => {
    for (const e of list.getEntries()) {
      if (!window.__cwv.lcpDone) {
        window.__cwv.lcp = e.startTime;
        window.__cwv.lcpEl = e.element ? (e.element.tagName + (e.element.getAttribute('src') ? ' src=' + e.element.getAttribute('src').slice(0, 120) : '')) : null;
      }
    }
  }).observe({ type: 'largest-contentful-paint', buffered: true });
  new PerformanceObserver((list) => {
    for (const e of list.getEntries()) if (!e.hadRecentInput) window.__cwv.cls += e.value;
  }).observe({ type: 'layout-shift', buffered: true });
  new PerformanceObserver((list) => {
    for (const e of list.getEntries()) window.__cwv.longTaskMs += Math.max(0, e.duration - 50);
  }).observe({ type: 'longtask', buffered: true });
  document.addEventListener('keydown', () => { window.__cwv.lcpDone = true; }, { once: true });
};

async function measureOne(browser, playwright, url, profile, run, args) {
  const devices = playwright.devices;
  const contextOpts = profile === 'mobile'
    ? { ...devices['Pixel 5'] }
    : { viewport: { width: 1350, height: 900 } };
  const context = await browser.newContext(contextOpts);
  await context.addInitScript(INIT);
  const page = await context.newPage();
  const cdp = await context.newCDPSession(page);
  if (profile === 'mobile' && args.mobileCpuThrottle > 1) {
    await cdp.send('Emulation.setCPUThrottlingRate', { rate: args.mobileCpuThrottle });
  }
  if (NETWORK_PRESETS[args.network]) {
    await cdp.send('Network.enable');
    await cdp.send('Network.emulateNetworkConditions', NETWORK_PRESETS[args.network]);
  }
  let requests = 0, thirdParty = 0, approxBytes = 0;
  const origin = new URL(url).host;
  page.on('requestfinished', (r) => { requests++; if (new URL(r.url()).host !== origin) thirdParty++; });
  page.on('response', async (resp) => {
    const len = parseInt(resp.headers()['content-length'] || '0', 10);
    if (len) approxBytes += len;
  });
  const result = { url, profile, run, ok: false, error: null };
  try {
    const resp = await page.goto(url, { waitUntil: 'load', timeout: args.timeoutMs });
    result.status = resp ? resp.status() : null;
    await page.waitForTimeout(args.waitMs);
    if (args.scroll) {
      await page.mouse.wheel(0, 1200);
      await page.waitForTimeout(1500);
    }
    const m = await page.evaluate(() => {
      const nav = performance.getEntriesByType('navigation')[0] || {};
      const fcp = (performance.getEntriesByName('first-contentful-paint')[0] || {}).startTime || null;
      const text = document.body ? document.body.innerText.replace(/\s+/g, ' ').trim() : '';
      return {
        lcp: window.__cwv.lcp, lcpEl: window.__cwv.lcpEl, cls: window.__cwv.cls, tbt: window.__cwv.longTaskMs,
        fcp, ttfb: nav.responseStart || null, dcl: nav.domContentLoadedEventEnd || null, load: nav.loadEventEnd || null,
        h1: [...document.querySelectorAll('h1')].map((h) => h.innerText.trim()).slice(0, 3),
        visibleChars: text.length,
      };
    });
    if (args.saveRendered) {
      const dir = args.saveRendered;
      fs.mkdirSync(dir, { recursive: true });
      const html = await page.content();
      const name = `${new URL(url).pathname.replace(/[^a-zA-Z0-9]+/g, '_') || 'root'}__${profile}__run${run}.html`;
      fs.writeFileSync(path.join(dir, name), html, 'utf-8');
      result.rendered_file = path.join(dir, name);
    }
    Object.assign(result, {
      lcp_ms: m.lcp === null ? null : Math.round(m.lcp), lcp_element: m.lcpEl,
      cls: Math.round(m.cls * 10000) / 10000, tbt_ms: Math.round(m.tbt),
      fcp_ms: m.fcp === null ? null : Math.round(m.fcp), ttfb_ms: m.ttfb === null ? null : Math.round(m.ttfb),
      dom_content_loaded_ms: m.dcl === null ? null : Math.round(m.dcl), load_ms: m.load === null ? null : Math.round(m.load),
      requests, third_party_requests: thirdParty, approx_transfer_bytes: approxBytes,
      h1: m.h1, visible_chars: m.visibleChars, ok: true,
    });
  } catch (e) {
    result.error = String(e.message || e).split('\n')[0];
  } finally {
    await context.close();
  }
  return result;
}

async function main() {
  let args;
  try { args = parseArgs(process.argv); } catch (e) { console.error('error: ' + e.message); process.exit(2); }
  let playwright, chromium;
  try {
    playwright = require('playwright');
    chromium = playwright.chromium;
  } catch (e) {
    console.error('error: Node Playwright not available (' + e.message.split('\n')[0] + '). Run scripts/preflight.py.');
    process.exit(3);
  }
  const urls = fs.readFileSync(args.urls, 'utf-8').split('\n').map((x) => x.trim()).filter((x) => x && !x.startsWith('#'));
  if (!urls.length) { console.error('error: no URLs'); process.exit(2); }

  const launchOpts = { args: args.noSandbox ? ['--no-sandbox'] : [] };
  if (args.chromium) launchOpts.executablePath = args.chromium;
  let browser;
  try {
    browser = await chromium.launch(launchOpts);
  } catch (e) {
    console.error('error: Chromium launch failed (' + String(e.message).split('\n')[0] + '). Run scripts/preflight.py --launch.');
    process.exit(3);
  }
  const version = browser.version();
  const runs = [];
  for (const url of urls) {
    for (const profile of args.profiles) {
      for (let r = 1; r <= args.runs; r++) {
        runs.push(await measureOne(browser, playwright, url, profile, r, args));
      }
    }
  }
  await browser.close();

  const summary = [];
  for (const url of urls) for (const profile of args.profiles) {
    const set = runs.filter((x) => x.url === url && x.profile === profile && x.ok);
    const lcpMed = median(set.map((x) => x.lcp_ms)), clsMed = median(set.map((x) => x.cls));
    summary.push({
      url, profile, runs_ok: set.length, runs_total: args.runs,
      lcp_ms_median: lcpMed, lcp_ms_max: set.length ? Math.max(...set.map((x) => x.lcp_ms || 0)) : null,
      cls_median: clsMed, cls_max: set.length ? Math.max(...set.map((x) => x.cls || 0)) : null,
      tbt_ms_median: median(set.map((x) => x.tbt_ms)),
      classification_lab: classify(lcpMed, clsMed),
      classification_note: 'Laboratory classification using Google LCP and CLS thresholds; not a field assessment.',
    });
  }

  const profileLabels = {
    mobile: `Pixel 5 device emulation, touch, CPU throttle ${args.mobileCpuThrottle}x`,
    desktop: 'Desktop 1350x900 viewport, no CPU throttle',
  };
  const out = {
    tool: 'lab_cwv', version: VERSION, generated_at: new Date().toISOString(),
    data_type: 'LABORATORY (headless Chromium). Not field data; not CrUX; not RUM.',
    environment: { node: process.version, platform: `${os.platform()} ${os.release()}`, chromium: version,
      chromium_executable: args.chromium || 'playwright default', headless: true, cold_cache_per_run: true },
    conditions: { profiles: args.profiles.map((p) => ({ name: p, description: profileLabels[p] })),
      network: args.network, network_preset: NETWORK_PRESETS[args.network], runs_per_url_profile: args.runs,
      wait_after_load_ms: args.waitMs, scroll_after_load: args.scroll, timeout_ms: args.timeoutMs,
      no_sandbox: args.noSandbox },
    thresholds_used: { good: GOOD, poor: POOR, source: 'Google Core Web Vitals thresholds (LCP 2.5 s / 4 s; CLS 0.1 / 0.25)' },
    limitations: [
      'Single machine and single network; results are not representative of real users, devices or networks.',
      'INP is NOT measured: no user interaction is simulated. TBT is reported as a main-thread blocking proxy only.',
      'CLS covers the load and one scroll window, not the full session.',
      'Each run starts with a fresh browser context (cold cache). Repeat-visit behaviour is not measured.',
      'Third-party scripts load live and vary run to run; their variance is part of the result.',
      'approx_transfer_bytes sums content-length headers and under-counts compressed or missing headers.',
      'Field data (CrUX, RUM) must be used for any statement about real-user Core Web Vitals.',
    ],
    runs, summary,
  };
  if (args.out) fs.writeFileSync(args.out, JSON.stringify(out, null, 2), 'utf-8');
  process.stdout.write(JSON.stringify(out.summary, null, 2) + '\n');
}

const os = require('os');
main().catch((e) => { console.error('error: ' + (e && e.message ? e.message : e)); process.exit(1); });
