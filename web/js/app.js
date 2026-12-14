/* Whorl user interface. */
(function () {
  'use strict';
  var Core = window.WhorlCore;
  var Protect = window.WhorlProtect;
  var state = {
    spec: null, source: 'all', staticMode: false, staticBundle: null,
    summary: null, tables: null, attrs: null, details: null,
    profile: 'none', compare: null
  };
  var PROFILE_HELP = {
    none: 'The browser reports its real values. This is what most browsers do today.',
    noise: 'Canvas, audio and text-metric outputs get random noise on every visit (Brave-style). Values change, so a smart tracker ignores them.',
    normalize: 'Common values for everyone: reduced user agent, UTC time zone, en-US, rounded screen, standard fonts and GPU (Tor / Firefox resistFingerprinting style).',
    normalize_noise: 'Both: normalized values plus randomized rendering outputs.'
  };

  function $(id) { return document.getElementById(id); }
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined) e.textContent = text;
    return e;
  }
  function pct(x, d) { return (x * 100).toFixed(d === undefined ? 1 : d) + '%'; }
  function fmtBits(b) { return b.toFixed(1); }
  function showError(msg) { var e = $('error'); e.textContent = msg; e.hidden = !msg; }

  async function getJSON(url, opts) {
    var r;
    try { r = await fetch(url, opts); } catch (e) {
      throw new Error('the Whorl server is not reachable (is `python run.py` still running?)');
    }
    var body = await r.json().catch(function () { return {}; });
    if (!r.ok) throw new Error(body.error || ('HTTP ' + r.status));
    return body;
  }

  // Data loading
  function loadScript(src) {
    return new Promise(function (resolve, reject) {
      var s = document.createElement('script');
      s.src = src;
      s.onload = resolve;
      s.onerror = function () { reject(new Error('could not load ' + src)); };
      document.body.append(s);
    });
  }

  async function detectMode() {
    var server = false;
    if (location.protocol !== 'file:') {
      try { await getJSON('api/health'); server = true; } catch (e) { server = false; }
    }
    if (server) {
      state.staticMode = false;
      state.spec = await getJSON('spec.json');
    } else {
      state.staticMode = true;
      if (!window.WHORL_DEMO) await loadScript('data/demo.js');
      state.staticBundle = window.WHORL_DEMO;
      state.spec = state.staticBundle.spec;
      state.source = 'synthetic';
      var b = $('mode-banner');
      b.textContent = 'Demo mode: no server is running, so your browser is compared with ' +
        state.staticBundle.summary.n + ' SYNTHETIC fingerprints and contributing is disabled. Run the Python app to collect real data.';
      b.hidden = false;
    }
    $('consent-version').textContent = state.spec.consent_version;
  }

  // Remember (on this device only) which fingerprint was contributed, so a
  // returning visitor is not counted as their own look-alike and does not
  // contribute twice. Only the fingerprint id is kept, never the deletion code.
  var STORE_KEY = 'whorl:contributed';
  function rememberContribution(fpId) {
    try { if (fpId) localStorage.setItem(STORE_KEY, fpId); else localStorage.removeItem(STORE_KEY); } catch (e) { /* storage blocked */ }
  }
  function contributedId() {
    try { return localStorage.getItem(STORE_KEY); } catch (e) { return null; }
  }

  async function loadData() {
    if (state.staticMode) {
      state.summary = state.staticBundle.summary;
      state.tables = state.staticBundle.tables;
    } else {
      var q = '?source=' + state.source;
      var res = await Promise.all([getJSON('api/summary' + q), getJSON('api/tables' + q)]);
      state.summary = res[0];
      state.tables = res[1];
    }
    var c = state.summary.counts || {};
    ['all', 'real', 'synthetic'].forEach(function (k) {
      var s = document.querySelector('[data-count="' + k + '"]');
      if (s) s.textContent = c[k] === undefined ? '–' : c[k];
    });
    document.querySelectorAll('.dataset-picker .seg').forEach(function (b) {
      b.classList.toggle('on', b.dataset.source === state.source);
      b.setAttribute('aria-pressed', b.dataset.source === state.source);
      b.disabled = state.staticMode && b.dataset.source !== 'synthetic';
    });
    $('synthetic-note').textContent = state.source === 'real' ? '' :
      'Comparisons include SYNTHETIC fingerprints (seeded generator, clearly labelled) so results exist before real participants contribute.';
  }

  // The first scan in this tab, kept for "Re-scan after changes". Hashed
  // values only, in sessionStorage, so it is gone when the tab is closed.
  var BASE_KEY = 'whorl:first-scan';
  function baseline() {
    try { return JSON.parse(sessionStorage.getItem(BASE_KEY) || 'null'); } catch (e) { return null; }
  }
  function setBaseline(snap) {
    try { if (snap) sessionStorage.setItem(BASE_KEY, JSON.stringify(snap)); else sessionStorage.removeItem(BASE_KEY); } catch (e) { /* storage blocked */ }
  }

  // Your position
  function selfAdjust() {
    // If you contributed this exact fingerprint, your own row is in the dataset
    // (in "all" and "real"): do not count yourself as a look-alike.
    if (state.staticMode || state.source === 'synthetic') return 0;
    var id = Core.fingerprintId(state.attrs, Core.keysOf(state.spec));
    return contributedId() === id && (state.tables.joint.none[id] || 0) > 0 ? 1 : 0;
  }

  function position(profileKey) {
    var spec = state.spec, n = state.tables.n;
    var self = Math.min(selfAdjust(), state.tables.n);
    var others = n - self;
    var seen = Core.applyDefense(spec, state.attrs, profileKey);
    var keys = Core.trackerKeys(spec, profileKey);
    var fid = Core.fingerprintId(seen, keys);
    var matches = Math.max(0, (state.tables.joint[profileKey][fid] || 0) - self);
    var tableKey = spec.profiles.filter(function (p) { return p.key === profileKey; })[0].normalize ? 'normalize' : 'none';
    var perAttr = state.tables.attributes[tableKey];
    var bits = {};
    keys.forEach(function (k) {
      var cnt = Math.max(0, (perAttr[k][Core.valueKey(k, seen[k])] || 0) - self);
      bits[k] = Core.surprisal(cnt, others);
    });
    return {
      seen: seen, keys: keys, fid: fid, matches: matches, others: others, bits: bits,
      jointBits: Math.log2((others + 1) / (matches + 1)), neededBits: Math.log2(others + 1)
    };
  }

  // Rendering
  function renderPanel1() {
    var p = position('none');
    var total = p.others + 1;
    if (p.matches === 0) {
      $('hero-num').textContent = '1 in ' + total;
      $('hero-sub').innerHTML = '';
      $('hero-sub').append('Your browser is ', el('strong', 'bad', 'UNIQUE'), ' among ' + total + ' browser' + (total > 1 ? 's' : '') + ' (you + ' + p.others + ' in the dataset).');
    } else {
      $('hero-num').textContent = (p.matches + 1) + ' in ' + total;
      $('hero-sub').textContent = 'Your fingerprint is shared with ' + p.matches + ' other browser' + (p.matches > 1 ? 's' : '') + ' in the dataset.';
    }
    $('fp-id').textContent = p.fid.replace(/(.{8})/g, '$1 ').trim();
    var v = $('verdict');
    v.className = 'verdict ' + (p.matches === 0 ? 'bad' : p.matches < 5 ? 'warn' : 'good');
    v.textContent = p.matches === 0 ? 'Trackable: cookies cleared, still identified'
      : p.matches < 5 ? 'Small crowd: easy to narrow down' : 'Hidden in a crowd of ' + (p.matches + 1);
    var ratio = Math.min(1, p.jointBits / Math.max(p.neededBits, 0.001));
    $('bits-fill').style.width = (ratio * 100).toFixed(1) + '%';
    $('bits-fill').className = p.matches === 0 ? 'bad' : 'warn';
    var sumBits = p.keys.reduce(function (s, k) { return s + p.bits[k]; }, 0);
    $('bits-text').innerHTML = '';
    $('bits-text').append('Identifying information: ', el('strong', null, fmtBits(p.jointBits) + ' bits'),
      ' of the ' + fmtBits(p.neededBits) + ' bits needed to single you out of ' + total + '. ',
      el('span', null, '(Sum over attributes: ' + fmtBits(sumBits) + ' bits; it overcounts because attributes are correlated.)'));
    var synth = state.summary.counts ? state.summary.counts.synthetic : 0;
    if (state.source !== 'real' && synth) {
      $('hero-sub').append(el('span', 'note', 'The dataset includes ' + synth + ' synthetic fingerprints.'));
    }
    $('tile-unique').textContent = pct(state.summary.joint.uniqueness, 0);
  }

  function renderPanel2() {
    var p = position('none');
    var H = {};
    state.summary.attributes.forEach(function (a) { H[a.key] = a; });
    var max = Math.max.apply(null, Object.keys(p.bits).map(function (k) { return p.bits[k]; }).concat([1]));
    var rows = state.spec.attributes.slice().sort(function (a, b) { return p.bits[b.key] - p.bits[a.key]; });
    var box = $('attr-rows');
    box.innerHTML = '';
    rows.forEach(function (a) {
      var value = state.attrs[a.key];
      var r = el('div', 'attr-row');
      r.setAttribute('role', 'row');
      var title = a.label + ' (' + a.group + ')\nYour value: ' + value + '\nYour bits: ' + p.bits[a.key].toFixed(2) +
        '\nDataset entropy: ' + (H[a.key] ? H[a.key].entropy.toFixed(2) : '–') + ' bits, ' + (H[a.key] ? H[a.key].distinct : '–') + ' distinct values';
      if (a.key === 'fonts' && state.details) title += '\nFonts: ' + state.details.fonts;
      r.title = title;
      r.append(el('span', 'attr-name', a.label));
      r.append(el('span', 'attr-val', value));
      var cell = el('span', 'attr-bits');
      var bar = el('span', 'bar');
      bar.style.width = (p.bits[a.key] / max * 100).toFixed(1) + '%';
      cell.append(bar, el('span', 'bar-num', p.bits[a.key].toFixed(1)));
      r.append(cell);
      r.append(el('span', 'attr-h', H[a.key] ? H[a.key].entropy.toFixed(1) : '–'));
      box.append(r);
    });
  }

  function renderPanel3() {
    var picker = $('profile-picker');
    if (!picker.childElementCount) {
      state.spec.profiles.forEach(function (prof) {
        var b = el('button', 'seg', prof.label);
        b.type = 'button';
        b.setAttribute('role', 'radio');
        b.dataset.profile = prof.key;
        b.addEventListener('click', function () { state.profile = prof.key; renderPanel3(); });
        picker.append(b);
      });
    }
    picker.querySelectorAll('.seg').forEach(function (b) {
      var on = b.dataset.profile === state.profile;
      b.classList.toggle('on', on);
      b.setAttribute('aria-checked', on);
    });
    $('profile-desc').textContent = PROFILE_HELP[state.profile];

    // chart: one bar per profile (single hue, selected one emphasised)
    var chart = $('defense-chart');
    chart.innerHTML = '';
    state.summary.profiles.forEach(function (prof) {
      var u = prof.adaptive.uniqueness;
      var col = el('div', 'dcol' + (prof.profile === state.profile ? ' sel' : ''));
      col.title = prof.label + ': ' + pct(u) + ' unique, ' + prof.adaptive.entropy.toFixed(2) + ' bits, re-identified on a 2nd visit: ' +
        pct(prof.linkability_adaptive) + '. A naive tracker using all attributes: ' + pct(prof.naive.uniqueness) + ' unique but ' +
        pct(prof.linkability_naive) + ' re-identified.';
      var val = el('div', 'dval', pct(u, 0));
      var track = el('div', 'dtrack');
      var bar = el('div', 'dbar');
      bar.style.height = Math.max(u * 100, 0.8).toFixed(1) + '%';
      track.append(bar);
      col.append(val, track, el('div', 'dlab', prof.label));
      col.addEventListener('click', function () { state.profile = prof.profile; renderPanel3(); });
      chart.append(col);
    });

    var base = state.summary.profiles[0].adaptive.uniqueness;
    var cur = state.summary.profiles.filter(function (p) { return p.profile === state.profile; })[0];
    var drop = (cur.adaptive.uniqueness - base) * 100;
    var t = $('tile-drop');
    t.textContent = (drop > 0 ? '+' : drop < 0 ? '−' : '±') + Math.abs(drop).toFixed(0) + ' pts';
    t.className = 'tile-num ' + (drop < 0 ? 'good-text' : '');

    var p = position(state.profile);
    $('tile-bits').textContent = fmtBits(p.jointBits);
    var you = $('you-under');
    you.innerHTML = '';
    var cls = p.matches === 0 ? 'bad' : p.matches < 5 ? 'warn' : 'good';
    var line = el('div', 'verdict ' + cls,
      state.profile === 'none'
        ? (p.matches === 0 ? 'Without a defense you are unique' : 'Without a defense you blend in with ' + p.matches + ' other browser' + (p.matches > 1 ? 's' : ''))
        : (p.matches === 0 ? 'If everyone used this defense, you would still be unique' :
          'If everyone used this defense, you would blend in with ' + p.matches + ' other browser' + (p.matches > 1 ? 's' : '')));
    you.append(line);
    if (state.profile !== 'none') {
      var changed = state.spec.attributes.filter(function (a) { return p.seen[a.key] !== state.attrs[a.key]; });
      you.append(el('p', null, changed.length + ' of 22 values changed: ' + changed.map(function (a) { return a.label; }).join(', ') + '.'));
    }
  }

  function renderProtect() {
    var browser = Protect.detectBrowser(navigator.userAgent, !!navigator.brave);
    $('browser-name').textContent = Protect.BROWSERS[browser];
    var steps = $('browser-steps');
    steps.innerHTML = '';
    Protect.BROWSER_STEPS[browser].forEach(function (t) { steps.append(el('li', null, t)); });

    var now = position('none');
    var risks = Protect.riskList(state.spec, now.bits, 5, 1);
    var box = $('risk-list');
    box.innerHTML = '';
    if (!risks.length) box.append(el('p', 'hint', 'None of your values is rare in this dataset. Nothing specific to change.'));
    risks.forEach(function (r) {
      var d = el('div', 'risk');
      var head = el('div', 'risk-head');
      head.append(el('span', null, r.label), el('span', 'risk-bits', r.bits.toFixed(1) + ' bits'));
      d.append(head, el('p', null, r.advice));
      box.append(d);
    });

    var after = position('normalize_noise');
    var total = now.others + 1;
    var w = $('whatif');
    w.innerHTML = '';
    [[now, 'Now', ''], [after, 'With protection', ' after']].forEach(function (x) {
      var t = el('div', 'tile' + (x[2] && x[0].matches > 0 ? x[2] : ''));
      t.append(el('div', 'tile-label', x[1]));
      t.append(el('div', 'tile-num', x[0].matches === 0 ? 'unique' : (x[0].matches + 1) + ' in ' + total));
      t.append(el('div', 'tile-label', x[0].matches === 0 ? 'no other browser looks like you'
        : 'you share it with ' + x[0].matches + ' other browser' + (x[0].matches > 1 ? 's' : '')));
      t.append(el('code', null, x[0].fid.slice(0, 16)));
      w.append(t);
    });

    var res = $('rescan-result');
    res.innerHTML = '';
    var c = state.compare;
    if (c) {
      var cls = c.verdict === 'better' ? 'good' : c.verdict === 'worse' ? 'bad' : 'warn';
      var text = {
        same: 'No change since your first scan: the same fingerprint.',
        better: 'Better: harder to single out than in your first scan.',
        worse: 'Worse: easier to single out than in your first scan.',
        changed: 'Your fingerprint changed, but you are as rare as before.'
      }[c.verdict];
      res.append(el('div', 'verdict ' + cls, text));
      var line = 'Look-alikes in the dataset: ' + c.matchesBefore + ' before, ' + c.matchesAfter + ' now. Identifying information: ' +
        fmtBits(c.bitsBefore) + ' bits before, ' + fmtBits(c.bitsAfter) + ' bits now.';
      res.append(el('p', null, line));
      if (c.changed.length) {
        var ul = el('ul');
        c.changed.forEach(function (a) {
          var dir = a.bitsAfter < a.bitsBefore - 0.05 ? ' (more common now)' : a.bitsAfter > a.bitsBefore + 0.05 ? ' (rarer now)' : '';
          ul.append(el('li', null, a.label + ': ' + fmtBits(a.bitsBefore) + ' bits before, ' + fmtBits(a.bitsAfter) + ' now' + dir));
        });
        res.append(el('p', null, c.changed.length + ' value' + (c.changed.length > 1 ? 's' : '') + ' changed:'), ul);
      }
      if (c.changed.some(function (x) { return x.bitsAfter > x.bitsBefore + 0.05; })) {
        res.append(el('p', 'hint', 'Changing one value by hand can make you rarer. Protecting browsers change many values at once, the same way for all their users.'));
      }
      if (c.newFingerprint) res.append(el('p', 'hint', 'A changed fingerprint also means a tracker that knew your old one has lost track of you, until it learns the new one.'));
    } else if (baseline()) {
      res.append(el('p', 'hint', 'Your first scan in this tab is saved. Change a setting, then press "Re-scan after changes".'));
    }
    $('forget-btn').disabled = !baseline();

    var ptr = $('delete-pointer');
    ptr.innerHTML = '';
    if (state.staticMode) {
      ptr.textContent = 'This demo stores nothing about you, so there is nothing to delete.';
    } else {
      var a = el('a', null, 'Delete my contribution');
      a.href = '#contribute';
      ptr.append('Shared your fingerprint with the class dataset? You can remove it at any time with your deletion code: ', a, '.');
    }
  }

  function renderDataset() {
    var s = state.summary, j = s.joint;
    var stats = $('dataset-stats');
    stats.innerHTML = '';
    [['Fingerprints', s.n + (state.source !== 'real' ? ' *' : '')], ['Unique', pct(j.uniqueness)],
     ['Entropy', j.entropy.toFixed(2) + ' bits'], ['Normalized entropy', j.normalized_entropy.toFixed(3)],
     ['Mean anonymity set', j.mean_anonymity_set.toFixed(2)], ['Bits to single out', s.bits_needed_to_single_out.toFixed(2)]]
      .forEach(function (kv) {
        var d = el('div', 'stat');
        d.append(el('div', 'stat-num', kv[1]), el('div', 'stat-label', kv[0]));
        stats.append(d);
      });
    if (state.source !== 'real') stats.append(el('p', 'full', '* includes ' + (s.counts ? s.counts.synthetic : s.n) + ' synthetic fingerprints'));

    var buckets = s.profiles[0].adaptive.distribution.map(function (d) { return d.bucket; });
    var colors = ['#1428c9', '#4f66ff', '#a3b0ff', '#dfe4ff'];
    var legend = $('sets-legend');
    legend.innerHTML = '';
    buckets.forEach(function (b, i) {
      var item = el('span', 'leg');
      var sw = el('i');
      sw.style.background = colors[i];
      item.append(sw, document.createTextNode('set size ' + b));
      legend.append(item);
    });
    var chart = $('sets-chart');
    chart.innerHTML = '';
    s.profiles.forEach(function (prof) {
      var row = el('div', 'srow');
      row.append(el('span', 'slab', prof.label));
      var bar = el('div', 'sbar');
      prof.adaptive.distribution.forEach(function (d, i) {
        if (!d.share) return;
        var seg = el('span', 'sseg');
        seg.style.width = (d.share * 100) + '%';
        seg.style.background = colors[i];
        seg.style.color = i < 2 ? '#ffffff' : '#12141a';
        seg.title = prof.label + ', set size ' + d.bucket + ': ' + pct(d.share) + ' of users (' + d.count + ')';
        if (d.share >= 0.08) seg.textContent = pct(d.share, 0);
        bar.append(seg);
      });
      row.append(bar);
      chart.append(row);
    });

    var tbl = el('table', 'data');
    var head = el('tr');
    ['Defense', 'Unique', 'Entropy', 'Re-identified (2nd visit)', 'Naive: unique', 'Naive: re-identified'].forEach(function (h) { head.append(el('th', null, h)); });
    tbl.append(head);
    s.profiles.forEach(function (p) {
      var tr = el('tr');
      [p.label, pct(p.adaptive.uniqueness), p.adaptive.entropy.toFixed(2) + ' bits', pct(p.linkability_adaptive),
       pct(p.naive.uniqueness), pct(p.linkability_naive)].forEach(function (v) { tr.append(el('td', null, v)); });
      tbl.append(tr);
    });
    $('defense-table').innerHTML = '';
    $('defense-table').append(tbl);

    var cb = $('consent-box'), btn = $('contribute-btn');
    var already = !state.staticMode && contributedId() === Core.fingerprintId(state.attrs, Core.keysOf(state.spec));
    if (already && $('receipt').hidden) {
      cb.disabled = true; btn.disabled = true;
      $('contribute-msg').textContent = 'This browser already contributed this fingerprint from this device. Use your deletion code below to remove it.';
    } else if (!state.staticMode) {
      cb.disabled = false;
      btn.disabled = !cb.checked;
      if (/already contributed/.test($('contribute-msg').textContent)) $('contribute-msg').textContent = '';
    }
    if (state.staticMode) {
      cb.disabled = true; btn.disabled = true;
      $('contribute-msg').textContent = 'Contributing needs the Python server (see README).';
      $('delete-form').querySelector('button').disabled = true;
    }
  }

  function renderAll() {
    if (!state.attrs) return;
    if (!state.summary.n) {
      $('results').hidden = true;
      $('protect').hidden = true;
      $('dataset').hidden = true;
      showError('This dataset is empty: no one has contributed a real fingerprint yet. Choose "All" or "Synthetic", or contribute yours.');
      return;
    }
    showError('');
    renderPanel1(); renderPanel2(); renderPanel3(); renderProtect(); renderDataset();
    $('results').hidden = false;
    $('protect').hidden = false;
    $('dataset').hidden = false;
  }

  // Actions
  function recordScan() {
    var snap = Protect.snapshot(state.spec, Core.valueKey, state.attrs, position('none'));
    var first = baseline();
    if (first) state.compare = Protect.compare(state.spec, first, snap);
    else { setBaseline(snap); state.compare = null; }
  }

  async function scan(target) {
    var btn = $('scan-btn');
    btn.disabled = true;
    btn.textContent = 'Scanning…';
    showError('');
    try {
      var r = await window.WhorlCollector.collect();
      state.attrs = r.attributes;
      state.details = r.details;
      if (state.summary.n) recordScan();
      renderAll();
      btn.textContent = 'Scan again';
      $(target || 'results').scrollIntoView({ behavior: 'smooth', block: target ? 'center' : 'start' });
    } catch (e) {
      showError('Scan failed: ' + e.message);
      btn.textContent = 'Scan my browser';
    } finally {
      btn.disabled = false;
    }
  }

  async function contribute() {
    if (!$('consent-box').checked || !state.attrs) return;
    var btn = $('contribute-btn');
    btn.disabled = true;
    try {
      var res = await getJSON('api/submit', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ consent: true, consent_version: state.spec.consent_version, attributes: state.attrs })
      });
      rememberContribution(res.fp_id);
      await loadData();
      $('deletion-code').textContent = res.deletion_code;
      $('receipt').hidden = false;
      $('contribute-box').hidden = true;
      renderAll();
    } catch (e) {
      $('contribute-msg').textContent = 'Could not store: ' + e.message;
      btn.disabled = false;
    }
  }

  async function deleteEntry(ev) {
    ev.preventDefault();
    var code = $('delete-input').value.trim();
    if (!code) return;
    try {
      var res = await getJSON('api/delete', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ deletion_code: code })
      });
      $('delete-msg').textContent = res.deleted ? 'Deleted. Your fingerprint is no longer in the dataset.' : 'No entry found for this code.';
      if (res.deleted) {
        if (contributedId()) {
          rememberContribution(null);
          $('receipt').hidden = true;
          $('contribute-box').hidden = false;
          $('consent-box').checked = false;
          $('contribute-btn').disabled = true;
        }
        $('delete-input').value = '';
        await loadData();
        if (!state.summary.n) { state.source = 'all'; await loadData(); }
        renderAll();
      }
    } catch (e) {
      $('delete-msg').textContent = 'Delete failed: ' + e.message;
    }
  }

  var ready = null;  // resolves when the dataset is loaded

  async function init() {
    // Bind the scan button at once: a click before the data has loaded waits for it.
    $('scan-btn').addEventListener('click', async function () {
      if (!(await ready)) return;
      scan();
    });
    ready = (async function () {
      try {
        await detectMode();
        await loadData();
        return true;
      } catch (e) {
        showError('Could not load data: ' + e.message);
        return false;
      }
    })();
    if (!(await ready)) return;
    $('consent-box').addEventListener('change', function () { $('contribute-btn').disabled = !this.checked || !state.attrs; });
    $('contribute-btn').addEventListener('click', contribute);
    $('delete-form').addEventListener('submit', deleteEntry);
    $('rescan-btn').addEventListener('click', function () { scan('rescan-result'); });
    $('forget-btn').addEventListener('click', function () {
      setBaseline(null);
      state.compare = null;
      if (state.attrs) recordScan();
      renderAll();
    });
    document.querySelectorAll('.dataset-picker .seg').forEach(function (b) {
      b.addEventListener('click', async function () {
        if (state.staticMode) return;
        var previous = state.source;
        state.source = b.dataset.source;
        try {
          await loadData();
          if (!state.summary.n) {
            state.source = previous;
            await loadData();
            renderAll();
            showError('The "' + b.dataset.source + '" dataset is still empty: nobody has contributed a real fingerprint yet. Scan, then contribute yours below.');
            return;
          }
          renderAll();
        } catch (e) { showError(e.message); }
      });
    });
    if (/[?&]autoscan=1/.test(location.search)) scan();
  }

  document.addEventListener('DOMContentLoaded', init);
})();
