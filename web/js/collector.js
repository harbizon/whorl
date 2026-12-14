/* FingerprintLab collector.
 * Runs the entropy sources of FingerprintJS v3.4.2 (MIT, vendored in
 * web/vendor/) and turns their raw output into the 22 named string
 * attributes defined in spec.json. Long outputs (canvas images, font lists,
 * math constants) are reduced to short SHA-256 digests so the raw data is
 * never stored. Nothing is sent anywhere by this file. */
(function (root) {
  'use strict';
  var sha256 = root.fplabSha256;

  function val(c, name) { return c[name] && 'value' in c[name] ? c[name].value : undefined; }
  function digest(x) { return sha256(typeof x === 'string' ? x : JSON.stringify(x)).slice(0, 12); }
  function str(x) { return x === undefined || x === null ? 'n/a' : String(x); }
  function flag(x) { return x ? 1 : 0; }

  function fromComponents(c) {
    var nav = root.navigator || {};
    var langs = [];
    (val(c, 'languages') || []).forEach(function (group) {
      (group || []).forEach(function (l) { if (langs.indexOf(l) < 0) langs.push(l); });
    });
    var res = val(c, 'screenResolution');
    var frame = val(c, 'screenFrame');
    var touch = val(c, 'touchSupport') || {};
    var video = val(c, 'videoCard');
    var canvas = val(c, 'canvas');
    var fonts = (val(c, 'fonts') || []).slice().sort();
    var plugins = (val(c, 'plugins') || []).map(function (p) { return p.name; }).sort();
    var gamut = val(c, 'colorGamut');
    var inverted = val(c, 'invertedColors');
    var dpr = root.devicePixelRatio || 1;
    var audio = val(c, 'audio');
    var canvasValue;
    if (!canvas || (!canvas.geometry && !canvas.text)) canvasValue = 'unsupported';
    else if (canvas.geometry === 'unstable' || canvas.text === 'unstable') canvasValue = 'unstable (randomized by browser)';
    else canvasValue = (canvas.winding ? 'w1' : 'w0') + ' #' + digest(canvas.geometry + '|' + canvas.text);

    return {
      userAgent: nav.userAgent || 'n/a',
      platform: str(val(c, 'platform')),
      vendor: (val(c, 'vendor') || '') + '|' + (val(c, 'vendorFlavors') || []).join(','),
      languages: langs.join(',') || 'n/a',
      timezone: str(val(c, 'timezone')),
      screen: res ? res[0] + 'x' + res[1] : 'n/a',
      screenFrame: frame ? frame.map(function (n) { return n === null ? 'x' : n; }).join(',') : 'n/a',
      pixelRatio: String(Math.round(dpr * 1000) / 1000),
      colorDepth: str(val(c, 'colorDepth')),
      mediaPrefs: (gamut || 'na') + '|' + (val(c, 'hdr') ? 'hdr' : 'sdr') + '|contrast:' + str(val(c, 'contrast')) +
        '|motion:' + flag(val(c, 'reducedMotion')) + '|forced:' + flag(val(c, 'forcedColors')) +
        '|inverted:' + (inverted === undefined ? 'na' : flag(inverted)) + '|mono:' + str(val(c, 'monochrome')),
      hardwareConcurrency: str(val(c, 'hardwareConcurrency')),
      deviceMemory: str(val(c, 'deviceMemory')),
      touch: str(touch.maxTouchPoints) + '|' + flag(touch.touchEvent) + '|' + flag(touch.touchStart),
      webgl: video ? (video.vendor || '?') + ' | ' + (video.renderer || '?') : 'n/a',
      misc: 'arch:' + (val(c, 'architecture') === undefined ? 'na' : val(c, 'architecture')) +
        '|pdf:' + (val(c, 'pdfViewerEnabled') === undefined ? 'na' : val(c, 'pdfViewerEnabled')) +
        '|oscpu:' + (val(c, 'osCpu') || 'na'),
      canvas: canvasValue,
      audio: audio === undefined ? 'n/a' : ({ '-1': 'n/a (suspended)', '-2': 'n/a (unsupported)', '-3': 'n/a (timeout)' }[String(audio)] || String(audio)),
      fontPreferences: val(c, 'fontPreferences') ? '#' + digest(val(c, 'fontPreferences')) : 'n/a',
      math: val(c, 'math') ? '#' + digest(val(c, 'math')) : 'n/a',
      fonts: fonts.length + ' fonts #' + digest(fonts.join(',')),
      plugins: plugins.length + ' plugins #' + digest(plugins.join(',')),
      storage: 's:' + flag(val(c, 'sessionStorage')) + '|l:' + flag(val(c, 'localStorage')) +
        '|idb:' + flag(val(c, 'indexedDB')) + '|odb:' + flag(val(c, 'openDatabase')) +
        '|cookies:' + flag(val(c, 'cookiesEnabled'))
    };
  }

  /** Human-friendly detail for a few attributes (display only, never stored). */
  function details(c) {
    var fonts = val(c, 'fonts') || [];
    return {
      fonts: fonts.length ? fonts.join(', ') : 'none of the probed fonts',
      plugins: (val(c, 'plugins') || []).map(function (p) { return p.name; }).join(', ') || 'none'
    };
  }

  async function collect() {
    if (!root.FingerprintJS) throw new Error('FingerprintJS engine not loaded');
    var agent = await root.FingerprintJS.load({ monitoring: false });
    var result = await agent.get();
    return { attributes: fromComponents(result.components), details: details(result.components) };
  }

  root.FPLabCollector = { collect: collect, fromComponents: fromComponents };
})(this);
