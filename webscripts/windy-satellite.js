// ==UserScript==
// @name         Windy Satellite Auto-Play + Radar Overlay
// @namespace    windy.autoplay
// @version      1.1
// @description  Enables radar overlay and clicks play on Windy satellite view
// @match        https://www.windy.com/*
// @run-at       document-idle
// @grant        none
// ==/UserScript==

(function () {
  'use strict';

  const PLAY_SELECTOR   = '.play-pause';
  const OVERLAY_SELECTOR = '[data-testid="radsat-toggle-radar-overlay"]';
  const CLICK_DELAY_MS  = 1500;   // let satellite frames load first
  const RETRY_INTERVAL  = 300;
  const RETRY_TIMEOUT   = 15000;

  function isSatelliteView() {
    return /satellite/i.test(location.pathname + location.search);
  }

  // Toggle is a div[role=checkbox] with aria-checked. Only click if not checked.
  function ensureOverlayEnabled() {
    const cb = document.querySelector(OVERLAY_SELECTOR);
    if (!cb) return false;
    if (cb.getAttribute('aria-checked') === 'true') {
      return true; // already enabled
    }
    cb.click();
    console.log('[WindyAutoPlay] enabled radar overlay');
    return true;
  }

  function clickPlay() {
    const btn = document.querySelector(PLAY_SELECTOR);
    if (!btn) return false;
    // Adjust if your build uses the opposite convention.
    // checkbox--off currently means paused -> click to play.
    btn.click();
    console.log('[WindyAutoPlay] clicked play');
    return true;
  }

  function run() {
    if (!isSatelliteView()) return;

    const start = Date.now();
    const timer = setInterval(() => {
      const overlayReady = ensureOverlayEnabled();
      // Only press play once overlay state is confirmed (or if it's absent,
      // wait until timeout before giving up on it).
      const overlaySettled =
        overlayReady || document.querySelector(OVERLAY_SELECTOR) !== null ||
        Date.now() - start > RETRY_TIMEOUT;

      if (overlaySettled && clickPlay()) {
        clearInterval(timer);
      } else if (Date.now() - start > RETRY_TIMEOUT) {
        clearInterval(timer);
        console.warn('[WindyAutoPlay] timed out waiting for controls');
      }
    }, RETRY_INTERVAL);
  }

  // SPA navigation: Windy changes URL without full reload
  let lastUrl = location.href;
  new MutationObserver(() => {
    if (location.href !== lastUrl) {
      lastUrl = location.href;
      setTimeout(run, CLICK_DELAY_MS);
    }
  }).observe(document, { subtree: true, childList: true });

  // Initial load
  setTimeout(run, CLICK_DELAY_MS);
})();