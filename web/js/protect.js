/* Whorl "Protect yourself": ranks the visitor's own attributes, gives a short
 * action for each, and compares a new scan with an earlier one.
 * A web page cannot change what the browser reports; it can only explain
 * what reduces the fingerprint and let the visitor check the effect. */
(function (root) {
  'use strict';

  var BROWSERS = {
    firefox: 'Firefox', brave: 'Brave', edge: 'Microsoft Edge', chrome: 'Google Chrome',
    safari: 'Safari', tor: 'Tor Browser', other: 'your browser'
  };

  // Browser-wide settings that change many attributes at once, strongest first.
  var BROWSER_STEPS = {
    firefox: [
      'Settings > Privacy & Security > Enhanced Tracking Protection: choose Strict (blocks known fingerprinting scripts).',
      'Strongest option: open about:config and set privacy.resistFingerprinting to true. Firefox then reports common values (UTC time zone, en-US, rounded window size, generic GPU). Some sites may look different.'
    ],
    brave: [
      'Keep Shields up (lion icon). Brave randomizes canvas, audio and font measurements for each site, so they stop identifying you.',
      'In brave://settings/shields keep fingerprinting protection on for all sites.'
    ],
    edge: [
      'Settings > Privacy, search, and services > Tracking prevention: choose Strict (blocks known fingerprinting scripts).',
      'Edge does not change the values it reports. For real protection use a browser that does (Firefox with resistFingerprinting, Brave or Tor Browser).'
    ],
    chrome: [
      'Chrome has no setting that hides fingerprint values. Keep it updated and avoid extensions that change how pages are drawn or what the browser reports.',
      'For real protection use a browser that does (Firefox with resistFingerprinting, Brave or Tor Browser), at least for private browsing.'
    ],
    safari: [
      'Settings > Advanced: turn on "Use advanced tracking and fingerprinting protection" and choose All browsing (by default it applies only to private windows).'
    ],
    tor: [
      'Tor Browser already makes all users look alike. Keep the window at its default size and do not install extra add-ons.'
    ],
    other: [
      'Look for a tracking or fingerprinting protection setting in your browser and turn it on.',
      'Browsers with real protection: Tor Browser, Firefox (resistFingerprinting) and Brave.'
    ]
  };

  // One short, practical action per attribute.
  var ADVICE = {
    userAgent: 'Keep the browser updated: old versions are rarer. Do not use user-agent switcher extensions, they usually make you stand out.',
    platform: 'Reported by every browser. Only a protecting browser can hide it.',
    vendor: 'Reported by every browser. Only a protecting browser can hide it.',
    languages: 'A list of several languages is rare. Keep one common language in the browser settings if you can.',
    timezone: 'Cannot be hidden by a setting in normal browsers. Firefox resistFingerprinting and Tor Browser report UTC.',
    screen: 'Rare screen sizes stand out. Firefox resistFingerprinting and Tor Browser round the window size (letterboxing).',
    screenFrame: 'Comes from your taskbar or dock size. Protecting browsers report zero.',
    pixelRatio: 'Browser zoom changes this value. Keep the zoom at 100%.',
    colorDepth: 'Common on most screens. Nothing to do.',
    mediaPrefs: 'Accessibility settings such as high contrast or reduced motion are visible to sites. Keep them if you need them.',
    hardwareConcurrency: 'Your number of CPU cores. Protecting browsers report a standard value.',
    deviceMemory: 'Your memory size. Protecting browsers report a standard value.',
    touch: 'Touch support. Low value, nothing practical to change.',
    webgl: 'Your graphics card name. Firefox resistFingerprinting and Tor Browser report a generic GPU.',
    misc: 'Low value, nothing practical to change.',
    canvas: 'How your device draws images. Brave randomizes it; Firefox resistFingerprinting and Tor Browser block it or ask first.',
    audio: 'How your device processes sound. Brave randomizes it; protecting browsers make it the same for everyone.',
    fontPreferences: 'How your device draws text. Brave randomizes it; Tor Browser makes it uniform.',
    math: 'Depends on the browser engine and CPU. Low value, nothing practical to change.',
    fonts: 'Every extra installed font makes you rarer. Remove fonts you do not need; protecting browsers expose only a standard set.',
    plugins: 'Standard in modern browsers. Nothing to do.',
    storage: 'Low value. Nothing practical to change.'
  };

  function detectBrowser(ua, isBrave) {
    ua = ua || '';
    if (isBrave) return 'brave';
    if (/Edg(?:e|A|iOS)?\//.test(ua)) return 'edge';
    if (/(?:Firefox|FxiOS)\//.test(ua)) return 'firefox';
    if (/(?:Chrome|CriOS)\//.test(ua)) return 'chrome';
    if (/Version\/[\d.]+.*Safari\//.test(ua)) return 'safari';
    return 'other';
  }

  // The attributes that identify this visitor most, with an action for each.
  function riskList(spec, bits, limit, minBits) {
    var lim = limit === undefined ? 5 : limit;
    var min = minBits === undefined ? 1 : minBits;
    return spec.attributes
      .map(function (a) { return { key: a.key, label: a.label, bits: bits[a.key] || 0, advice: ADVICE[a.key] || '' }; })
      .filter(function (r) { return r.bits >= min; })
      .sort(function (x, y) { return y.bits - x.bits || (x.key < y.key ? -1 : 1); })
      .slice(0, lim);
  }

  // A scan as remembered for comparison: hashed values only, never raw values.
  function snapshot(spec, valueKey, attrs, pos) {
    var vk = {}, bits = {};
    spec.attributes.forEach(function (a) {
      vk[a.key] = valueKey(a.key, attrs[a.key]);
      bits[a.key] = Math.round((pos.bits[a.key] || 0) * 1000) / 1000;
    });
    return { fid: pos.fid, matches: pos.matches, jointBits: Math.round(pos.jointBits * 1000) / 1000, vk: vk, bits: bits };
  }

  function compare(spec, before, after) {
    var changed = spec.attributes.filter(function (a) { return before.vk[a.key] !== after.vk[a.key]; })
      .map(function (a) { return { key: a.key, label: a.label, bitsBefore: before.bits[a.key], bitsAfter: after.bits[a.key] }; });
    var verdict;
    if (!changed.length) verdict = 'same';
    else if (after.matches > before.matches || after.jointBits < before.jointBits - 0.05) verdict = 'better';
    else if (after.matches < before.matches || after.jointBits > before.jointBits + 0.05) verdict = 'worse';
    else verdict = 'changed';
    return {
      changed: changed, verdict: verdict,
      matchesBefore: before.matches, matchesAfter: after.matches,
      bitsBefore: before.jointBits, bitsAfter: after.jointBits,
      newFingerprint: before.fid !== after.fid
    };
  }

  var api = {
    BROWSERS: BROWSERS, BROWSER_STEPS: BROWSER_STEPS, ADVICE: ADVICE,
    detectBrowser: detectBrowser, riskList: riskList, snapshot: snapshot, compare: compare
  };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.WhorlProtect = api;
})(this);
