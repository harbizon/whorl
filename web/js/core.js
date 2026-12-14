/* FingerprintLab core: canonical fingerprint ids, defenses and surprisal.
 * Mirrors fplab/spec.py, fplab/defense.py and fplab/metrics.py exactly;
 * tests/test_js.mjs runs shared test vectors through both implementations. */
(function (root) {
  'use strict';
  var sha256 = (typeof module !== 'undefined' && module.exports) ? require('./sha256.js') : root.fplabSha256;

  function keysOf(spec) { return spec.attributes.map(function (a) { return a.key; }); }

  function canonical(attrs, keys) {
    return keys.map(function (k) { return k + '=' + (attrs[k] === undefined ? '' : attrs[k]); }).join('\n');
  }
  function fingerprintId(attrs, keys) { return sha256(canonical(attrs, keys)).slice(0, 32); }
  function valueKey(key, value) { return sha256(key + '=' + value).slice(0, 16); }

  // --- user agent reduction (same order and patterns as defense.py) ---
  var BROWSERS = [
    ['Edge', /Edg(?:e|A|iOS)?\/(\d+)/], ['Opera', /(?:OPR|OPT)\/(\d+)/], ['Samsung', /SamsungBrowser\/(\d+)/],
    ['Firefox', /(?:Firefox|FxiOS)\/(\d+)/], ['Chrome', /(?:Chrome|CriOS|HeadlessChrome)\/(\d+)/],
    ['Safari', /Version\/(\d+)(?:\.\d+)*.*Safari\//]];
  function browserFamily(ua) {
    for (var i = 0; i < BROWSERS.length; i++) {
      var m = BROWSERS[i][1].exec(ua);
      if (m) return [BROWSERS[i][0], m[1]];
    }
    return ['Other', '0'];
  }
  function osFamily(ua) {
    if (ua.indexOf('Windows') >= 0) return 'Windows';
    if (ua.indexOf('Android') >= 0) return 'Android';
    if (/iPhone|iPad|iPod/.test(ua)) return 'iOS';
    if (ua.indexOf('CrOS') >= 0) return 'ChromeOS';
    if (ua.indexOf('Mac OS X') >= 0 || ua.indexOf('Macintosh') >= 0) return 'macOS';
    if (ua.indexOf('Linux') >= 0 || ua.indexOf('X11') >= 0) return 'Linux';
    return 'Other';
  }
  function uaReduce(ua) {
    var b = browserFamily(ua);
    return b[0] + '/' + b[1] + ' (' + osFamily(ua) + ')';
  }
  function bucketScreen(value, step) {
    var m = /^(\d+)x(\d+)$/.exec(value || '');
    if (!m) return value;
    var w = Math.max(step[0], Math.floor(+m[1] / step[0]) * step[0]);
    var h = Math.max(step[1], Math.floor(+m[2] / step[1]) * step[1]);
    return w + 'x' + h;
  }
  function normalizeValue(attr, value) {
    var r = attr.normalize;
    if (!r) return value;
    if (r.op === 'set') return r.value;
    if (r.op === 'ua_reduce') return uaReduce(value);
    if (r.op === 'bucket_screen') return bucketScreen(value, r.step);
    throw new Error('unknown normalize op ' + r.op);
  }
  function randomHex(n) {
    var out = '', hex = '0123456789abcdef';
    var c = root.crypto || (typeof globalThis !== 'undefined' && globalThis.crypto);
    var bytes = new Uint8Array(n);
    if (c && c.getRandomValues) c.getRandomValues(bytes);
    else for (var i = 0; i < n; i++) bytes[i] = Math.floor(Math.random() * 256);
    for (var j = 0; j < n; j++) out += hex[bytes[j] & 15];
    return out;
  }
  function profileOf(spec, key) {
    for (var i = 0; i < spec.profiles.length; i++) if (spec.profiles[i].key === key) return spec.profiles[i];
    throw new Error('unknown profile ' + key);
  }
  function applyDefense(spec, attrs, profileKey) {
    var prof = profileOf(spec, profileKey), out = {};
    spec.attributes.forEach(function (a) {
      var v = attrs[a.key] === undefined ? '' : attrs[a.key];
      if (prof.noise && a.noise) v = 'noise:' + randomHex(12);
      else if (prof.normalize) v = normalizeValue(a, v);
      out[a.key] = v;
    });
    return out;
  }
  function trackerKeys(spec, profileKey) {
    var prof = profileOf(spec, profileKey);
    return spec.attributes.filter(function (a) { return !(prof.noise && a.noise); }).map(function (a) { return a.key; });
  }
  function surprisal(count, n) { return count <= 0 ? Math.log2(n + 1) : Math.log2(n / count); }

  var api = {
    keysOf: keysOf, canonical: canonical, fingerprintId: fingerprintId, valueKey: valueKey,
    browserFamily: browserFamily, osFamily: osFamily, uaReduce: uaReduce, bucketScreen: bucketScreen,
    normalizeValue: normalizeValue, applyDefense: applyDefense, trackerKeys: trackerKeys,
    surprisal: surprisal, profileOf: profileOf, sha256: sha256
  };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.FPLabCore = api;
})(this);
