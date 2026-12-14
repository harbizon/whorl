// Helper for test_js_parity.py: reads vectors from argv[2], prints JS results as JSON.
'use strict';
const fs = require('fs');
const path = require('path');
const core = require(path.join(__dirname, '..', 'web', 'js', 'core.js'));
const spec = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'web', 'spec.json'), 'utf8'));
const v = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const keys = core.keysOf(spec);
const out = {
  sha: v.strings.map(core.sha256),
  ua: v.user_agents.map(core.uaReduce),
  ids: v.records.map((r) => core.fingerprintId(r, keys)),
  valueKeys: v.records.map((r) => keys.map((k) => core.valueKey(k, r[k]))),
  normalized: v.records.map((r) => core.applyDefense(spec, r, 'normalize')),
  normIds: v.records.map((r) => {
    const seen = core.applyDefense(spec, r, 'normalize_noise');
    return core.fingerprintId(seen, core.trackerKeys(spec, 'normalize_noise'));
  }),
  noiseChanged: v.records.slice(0, 3).map((r) => {
    const seen = core.applyDefense(spec, r, 'noise');
    return keys.filter((k) => seen[k] !== r[k]);
  }),
};
process.stdout.write(JSON.stringify(out));
