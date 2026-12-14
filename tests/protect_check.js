// Helper for test_protect.py: runs web/js/protect.js on fixed inputs and prints JSON.
'use strict';
const fs = require('fs');
const path = require('path');
const core = require(path.join(__dirname, '..', 'web', 'js', 'core.js'));
const protect = require(path.join(__dirname, '..', 'web', 'js', 'protect.js'));
const spec = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'web', 'spec.json'), 'utf8'));
const v = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));

const browsers = v.user_agents.map((ua) => protect.detectBrowser(ua, false));
const bits = {};
spec.attributes.forEach((a, i) => { bits[a.key] = i % 4 === 0 ? 0.5 : i; });
const risks = protect.riskList(spec, bits, 5, 1).map((r) => [r.key, r.bits, r.advice.length > 0]);

const rec = v.record;
const pos = (matches, jointBits) => ({ fid: core.fingerprintId(rec, core.keysOf(spec)), matches, jointBits, bits });
const first = protect.snapshot(spec, core.valueKey, rec, pos(0, 9));
const same = protect.compare(spec, first, protect.snapshot(spec, core.valueKey, rec, pos(0, 9)));
const changedRec = Object.assign({}, rec, { timezone: 'UTC', languages: 'en-US' });
const changedPos = { fid: core.fingerprintId(changedRec, core.keysOf(spec)), matches: 6, jointBits: 6.2, bits };
const better = protect.compare(spec, first, protect.snapshot(spec, core.valueKey, changedRec, changedPos));
const worse = protect.compare(spec, protect.snapshot(spec, core.valueKey, changedRec, changedPos), first);

process.stdout.write(JSON.stringify({
  browsers,
  brave: protect.detectBrowser(v.user_agents[0], true),
  risks,
  adviceKeys: Object.keys(protect.ADVICE).sort(),
  stepKeys: Object.keys(protect.BROWSER_STEPS).sort(),
  browserKeys: Object.keys(protect.BROWSERS).sort(),
  snapshotHasRawValues: JSON.stringify(first).includes(rec.userAgent),
  same: [same.verdict, same.changed.length, same.newFingerprint],
  better: [better.verdict, better.changed.map((c) => c.key).sort(), better.matchesBefore, better.matchesAfter, better.newFingerprint],
  worse: worse.verdict,
}));
