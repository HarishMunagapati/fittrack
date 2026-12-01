// Phase 3B harness: run the real Code nodes outside n8n and assert behaviour.
// Run with Node 18+: node tests/phase3b_harness.mjs
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { fileURLToPath } from 'node:url';

const R = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const W = path.join(R, 'n8n', 'workflows');

function load(name) { return JSON.parse(fs.readFileSync(path.join(W, name), 'utf8')); }
function codeOf(wf, name) {
  const n = wf.nodes.find((x) => x.name === name);
  if (!n || typeof n.parameters?.jsCode !== 'string') throw new Error(`no Code node ${name} in ${wf.name}`);
  return n.parameters.jsCode;
}
function run(code, input, prior = {}) {
  const items = (Array.isArray(input) ? input : [input]).map((json) => ({ json }));
  const sandbox = {
    $input: { all: () => items, first: () => items[0] },
    $: (name) => ({ first: () => ({ json: prior[name] }), all: () => prior[name + '__all'] || [{ json: prior[name] }] }),
    $now: { format: () => '2026-11-30' },
    Buffer, console,
  };
  vm.createContext(sandbox);
  const out = vm.runInContext(`(function(){${code}\n})()`, sandbox, { timeout: 10000 });
  return Array.isArray(out) ? out.map((o) => o.json) : out;
}

let pass = 0; const fails = [];
function ok(cond, msg) { if (cond) pass++; else fails.push(msg); }
function eq(a, b, msg) { ok(JSON.stringify(a) === JSON.stringify(b), `${msg}: got ${JSON.stringify(a)} want ${JSON.stringify(b)}`); }

const yamlCode = codeOf(load('fittrack_yaml.json'), 'Parse Validate Serialize YAML');
const daily = load('fittrack_get_daily_log.json');
const transform = codeOf(daily, 'Format Success');
const summary = load('fittrack_get_summary.json');
const sumCompute = codeOf(summary, 'Compute Summary');
const summaryPrep = codeOf(summary, 'Prepare Summary Read');
const hist = load('fittrack_get_history.json');
const histPrep = codeOf(hist, 'Prepare History Read');
const histSel = codeOf(hist, 'Select Dates');
const histEntry = codeOf(hist, 'Compute History Entry');
const histAgg = codeOf(hist, 'Aggregate History');
const cal = load('fittrack_get_calendar.json');
const calPrep = codeOf(cal, 'Prepare Calendar Read');
const calSel = codeOf(cal, 'Select Dates');
const calEntry = codeOf(cal, 'Compute Calendar Entry');
const calAgg = codeOf(cal, 'Aggregate Calendar');

// A) daily_transform vs build.py output (data.json ground truth)
const ylog = fs.readFileSync(path.join(R, 'logs/2026-11-27.yaml'), 'utf8');
const parsed = run(yamlCode, { operation: 'parse', content: ylog, schema: 'daily_log', source_path: 'logs/2026-11-27.yaml' }, {})[0];
ok(parsed.success === true, `yaml parse 2026-11-27: ${parsed.error_message}`);
const entryOut = run(transform, { success: true, date: '2026-11-27', data: parsed.data, sha: parsed.sha }, {})[0];
ok(entryOut.success === true, 'transform success');
const dataJson = JSON.parse(fs.readFileSync(path.join(R, 'data.json'), 'utf8'));
const truth = dataJson.find((e) => e.date === '2026-11-27');
const e = entryOut.data;
for (const k of ['date', 'weight', 'calories', 'protein', 'carbs', 'fat', 'water', 'steps', 'bodyFat', 'waist', 'sleepHours', 'restingHr', 'workoutCalories', 'netCalories']) {
  eq(e[k], truth[k], `field ${k}`);
}
eq(e.meals.length, truth.meals.length, 'meals length');
eq(e.workouts.length, truth.workouts.length, 'workouts length');
eq(e.netCalories, e.calories - e.workoutCalories, 'net = cal - workoutCal');
for (const k of ['caloriesTarget', 'proteinTarget', 'waterTarget', 'stepsGoal', 'workoutCalories', 'netCalories']) ok(k in e, `camelCase key ${k} present`);

// B) summary_compute
const entry = e;
const profParsed = run(yamlCode, { operation: 'parse', content: fs.readFileSync(path.join(R, 'profile.yaml'), 'utf8'), schema: 'none', source_path: 'profile.yaml' }, {})[0];
ok(profParsed.success === true, `profile parse: ${profParsed.error_message}`);
const sumObj = run(sumCompute, { success: true, data: entry }, { 'Parse Profile': { success: true, data: profParsed.data } })[0];
ok(sumObj.success === true, 'summary success');
const s = sumObj.data;
eq(s.net_calories, entry.calories - entry.workoutCalories, 'summary net');
eq(s.meal_count, entry.meals.length, 'summary meal_count');
eq(s.workout_count, entry.workouts.length, 'summary workout_count');
eq(s.weight, 74.0, 'summary weight');
ok(s.calories_target > 0, 'summary calories_target resolved from profile');
const entryZero = Object.assign({}, entry, { caloriesTarget: 0, proteinTarget: 0 });
const sumZero = run(sumCompute, { success: true, data: entryZero }, { 'Parse Profile': { success: true, data: profParsed.data } })[0].data;
ok(sumZero.calories_target > 0, 'zero target falls back to profile');
ok(sumZero.protein_target > 0, 'zero protein target falls back to profile');

// C) history
const histCtx = run(histPrep, { start_date: '2026-11-01', end_date: '2026-11-30', limit: 3 }, {})[0];
ok(histCtx.mode === 'list' && histCtx.path === 'logs', 'history prepare emits list request');
const logs = [
  { name: '2026-11-27.yaml', path: 'logs/2026-11-27.yaml' },
  { name: '2026-11-28.yaml', path: 'logs/2026-11-28.yaml' },
  { name: '2026-11-29.yaml', path: 'logs/2026-11-29.yaml' },
  { name: '2026-10-01.yaml', path: 'logs/2026-10-01.yaml' },
  { name: 'README.md', path: 'logs/README.md' },
];
const selItems = run(histSel, { success: true, logs }, { 'Prepare History Read': histCtx });
ok(selItems.length === 3, `history select keeps limit (got ${selItems.length})`);
ok(selItems.every((x) => x.date >= '2026-11-01' && x.date <= '2026-11-30'), 'history select range');
eq(selItems[0].date, '2026-11-27', 'history select most-recent order');
const okData = { success: true, data: entry };
const failData = { success: false, date: '2026-11-28', error: 'YAML_PARSE_ERROR', message: 'bad yaml' };
const ent1 = run(histEntry, okData, {})[0];
const ent2 = run(histEntry, failData, {})[0];
ok(ent1.date === '2026-11-27' && ent1.calories === entry.calories, 'history entry success');
ok(ent2.__warning === true && ent2.error === 'YAML_PARSE_ERROR', 'history entry warning');
const agg = run(histAgg, selItems, { 'Compute History Entry__all': [{ json: ent2 }, { json: ent1 }] })[0].data;
ok(agg.days.length === 1 && agg.warnings.length === 1, 'history aggregate counts');
eq(agg.days[0].date, '2026-11-27', 'history aggregate sorted');
eq(agg.total_matched, 3, 'history aggregate total_matched');
const emptySel = run(histSel, { success: true, logs: [] }, { 'Prepare History Read': histCtx });
ok(emptySel.length === 1 && emptySel[0].__empty === true, 'history empty sentinel');
const emptyAgg = run(histAgg, [emptySel[0]], {})[0].data;
ok(emptyAgg.days.length === 0 && emptyAgg.warnings.length === 0, 'history aggregate empty');

// D) calendar + leap year
const calCtx = run(calPrep, { year: 2024, month: 2 }, {})[0];
ok(calCtx.mode === 'list' && calCtx.year === 2024 && calCtx.month === 2, 'calendar prepare');
const leapLogs = [
  { name: '2024-02-29.yaml', path: 'x' }, { name: '2024-02-01.yaml', path: 'x' },
  { name: '2024-03-01.yaml', path: 'x' }, { name: '2023-02-28.yaml', path: 'x' },
];
const calSelItems = run(calSel, { success: true, logs: leapLogs }, { 'Prepare Calendar Read': calCtx });
eq(calSelItems.map((x) => x.date), ['2024-02-01', '2024-02-29'], 'calendar leap-month select');
const calEnt = run(calEntry, okData, {})[0];
ok(calEnt.date === '2026-11-27' && calEnt.meal_count === entry.meals.length && !('calories_target' in calEnt), 'calendar entry fields');
const calAggObj = run(calAgg, calSelItems, { 'Compute Calendar Entry__all': [{ json: calEnt }] })[0].data;
ok(calAggObj.count === 1 && calAggObj.days.length === 1, 'calendar aggregate');
const calEmpty = run(calSel, { success: true, logs: leapLogs }, { 'Prepare Calendar Read': run(calPrep, { year: 2025, month: 6 }, {})[0] });
ok(calEmpty.length === 1 && calEmpty[0].__empty === true, 'calendar empty month sentinel');

// E) input validation
ok(run(histPrep, { start_date: '2026-13-01' }, {})[0].error === 'INVALID_INPUT', 'history rejects bad date');
ok(run(histPrep, { limit: 0 }, {})[0].error === 'INVALID_INPUT', 'history rejects limit 0');
ok(run(histPrep, { start_date: '2026-11-30', end_date: '2026-11-01' }, {})[0].error === 'INVALID_INPUT', 'history rejects reversed range');
ok(run(calPrep, { year: 2026, month: 13 }, {})[0].error === 'INVALID_INPUT', 'calendar rejects month 13');
ok(run(summaryPrep, { date: '2026-02-30' }, {})[0].error === 'INVALID_INPUT', 'summary rejects invalid day');

console.log(`\nPASS ${pass}  FAIL ${fails.length}`);
for (const f of fails) console.log('  FAIL:', f);
process.exit(fails.length ? 1 : 0);