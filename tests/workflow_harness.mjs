// Executes the Phase 3A Code nodes outside n8n.
// Run with Node 18+: node tests/workflow_harness.mjs
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const workflows = path.join(root, 'n8n', 'workflows');

function load(name) {
  return JSON.parse(fs.readFileSync(path.join(workflows, name), 'utf8'));
}
function codeOf(workflow, nodeName) {
  const node = workflow.nodes.find((candidate) => candidate.name === nodeName);
  if (!node || typeof node.parameters?.jsCode !== 'string') {
    throw new Error(`no Code node named ${nodeName} in ${workflow.name}`);
  }
  return node.parameters.jsCode;
}

const readPrepare = codeOf(load('fittrack_github_read.json'), 'Prepare Read Request');
const readNormalize = codeOf(load('fittrack_github_read.json'), 'Normalize Read Response');
const writePrepare = codeOf(load('fittrack_github_write.json'), 'Prepare Write Request');
const writeNormalize = codeOf(load('fittrack_github_write.json'), 'Normalize Write Response');
const yamlCode = codeOf(load('fittrack_yaml.json'), 'Parse Validate Serialize YAML');

function run(code, input, prior = {}) {
  const items = Array.isArray(input) ? input.map((json) => ({ json })) : [{ json: input }];
  const sandbox = {
    $input: { all: () => items, first: () => items[0] },
    $: (name) => ({ first: () => ({ json: prior[name] }), all: () => [{ json: prior[name] }] }),
    Buffer,
  };
  vm.createContext(sandbox);
  return vm.runInContext(`(function(){${code}\n})()`, sandbox, { timeout: 10000 })[0].json;
}

let passed = 0;
const failures = [];
function ok(name, condition, detail) {
  if (condition) {
    passed++;
    return;
  }
  failures.push({ name, detail });
}

function sorted(value) {
  if (Array.isArray(value)) return value.map(sorted);
  if (value && typeof value === 'object') {
    return Object.fromEntries(Object.keys(value).sort().map((key) => [key, sorted(value[key])]));
  }
  return value;
}
const same = (a, b) => JSON.stringify(sorted(a)) === JSON.stringify(sorted(b));

const logPath = 'logs/2026-11-29.yaml';
const logText = fs.readFileSync(path.join(root, logPath), 'utf8');
const yamlParse = (content, extra = {}) => run(yamlCode, { operation: 'parse', content, ...extra });
const yamlSerialize = (data, extra = {}) => run(yamlCode, { operation: 'serialize', data, ...extra });
const readContext = (input) => run(readPrepare, input);
const readResponse = (input, context) => run(readNormalize, input, { 'Prepare Read Request': context });
const writeContext = (input) => run(writePrepare, input);
const writeResponse = (input, context) => run(writeNormalize, input, { 'Prepare Write Request': context });

// --- YAML parse / validate / serialize -------------------------------------

let result = yamlParse(logText, { source_path: logPath });
ok('parse current log', result.success === true && result.data.date === '2026-11-29', result);
ok('parse does not invent meal ids', result.success && !('id' in result.data.meals[0]), result);

const serialized = yamlSerialize(result.data, { source_path: logPath });
ok('serialize current log', serialized.success === true && serialized.content.includes('meals:'), serialized);
const reparsed = yamlParse(serialized.content, { source_path: logPath });
ok('serialize roundtrip', reparsed.success && same(reparsed.data, result.data), reparsed);
ok('serialize does not invent meal ids', serialized.success && !serialized.content.includes('id:'), serialized);

result = yamlParse('date: 2026-11-29\nweight: &anchor 70\n', { source_path: logPath });
ok('reject YAML anchors', !result.success && result.error_code === 'YAML_PARSE_ERROR', result);

result = yamlParse('date: 2026-11-29\nweight: true\n', { source_path: logPath });
ok('reject schema violation', !result.success && result.error_code === 'VALIDATION_ERROR' && result.errors.length > 0, result);

result = yamlParse('date: 2026-11-29\nmeals:\n  - items: [Pongal]\n', { source_path: logPath });
ok('reject meal without category', !result.success && result.error_code === 'VALIDATION_ERROR', result);

result = yamlParse('date: 2026-11-29\nnotes: |\n  line one\n  line two\n', { schema: 'none' });
ok('block scalar', result.success && result.data.notes === 'line one\nline two\n', result);

result = yamlParse('date: 2026-11-29\ncustom: keep\nnested:\n  x: 1\nmeals: []\n', { schema: 'none' });
const customSerialized = result.success ? yamlSerialize(result.data, { schema: 'none' }) : result;
const customReparsed = customSerialized.success ? yamlParse(customSerialized.content, { schema: 'none' }) : customSerialized;
ok('preserve unknown fields', customReparsed.success && customReparsed.data.custom === 'keep' && customReparsed.data.nested.x === 1, customReparsed);

result = yamlParse(logText, { source_path: logPath, sha: 'a'.repeat(40) });
ok('parse echoes sha', result.success && result.sha === 'a'.repeat(40), result);

// --- GitHub read -----------------------------------------------------------

let context = readContext({ date: '2026-11-29' });
ok('read builds file URL', context.api_url === 'https://api.github.com/repos/HarishMunagapati/fittrack/contents/logs/2026-11-29.yaml?per_page=100&ref=master' && context.date === '2026-11-29', context);
context = readContext({ mode: 'list', path: 'logs' });
ok('read builds list URL', context.mode === 'list' && context.api_url.includes('/contents/logs?per_page=100&ref=master'), context);
ok('read rejects traversal', readContext({ path: '../profile.yaml' }).error_code === 'INVALID_INPUT');
ok('read rejects invalid date', readContext({ date: '2026-02-30' }).error_code === 'INVALID_INPUT');

const fileContext = readContext({ date: '2026-11-29' });
const base64 = Buffer.from(logText, 'utf8').toString('base64');
result = readResponse({ statusCode: 200, body: { content: base64, sha: 'a'.repeat(40), path: logPath, encoding: 'base64', size: logText.length } }, fileContext);
ok('read file success', result.success && result.content === logText && result.sha === 'a'.repeat(40) && result.exists === true, result);

result = readResponse({ statusCode: 404, body: { message: 'Not Found' } }, fileContext);
ok('read 404 is FILE_NOT_FOUND', !result.success && result.error_code === 'FILE_NOT_FOUND' && result.exists === false, result);

result = readResponse({ statusCode: 401, body: { message: 'Bad credentials' } }, fileContext);
ok('read 401 is auth error', !result.success && result.error_code === 'GITHUB_AUTH_ERROR', result);

result = readResponse({ statusCode: 403, body: { message: 'Resource not accessible by personal access token' } }, fileContext);
ok('read 403 is permission error', !result.success && result.error_code === 'GITHUB_PERMISSION_ERROR', result);

result = readResponse({ statusCode: 403, body: { message: 'API rate limit exceeded' } }, fileContext);
ok('read rate limit is retryable network error', !result.success && result.error_code === 'GITHUB_NETWORK_ERROR' && result.retryable === true, result);

result = readResponse({ statusCode: 500, body: {} }, fileContext);
ok('read 500 is retryable network error', !result.success && result.error_code === 'GITHUB_NETWORK_ERROR' && result.retryable === true, result);

result = readResponse({ statusCode: 200, body: [] }, fileContext);
ok('read rejects directory in file mode', !result.success && result.error_code === 'GITHUB_API_ERROR', result);

const listContext = readContext({ mode: 'list', path: 'logs' });
result = readResponse({ statusCode: 200, body: [
  { name: '2026-11-29.yaml', path: 'logs/2026-11-29.yaml', sha: 'b'.repeat(40), size: 10, type: 'file' },
  { name: '2026-11-28.yaml', path: 'logs/2026-11-28.yaml', sha: 'a'.repeat(40), size: 10, type: 'file' },
  { name: 'notes.md', path: 'logs/notes.md', sha: 'c'.repeat(40), size: 10, type: 'file' },
] }, listContext);
ok('list sorts and filters logs', result.success && result.count === 3 && result.logs.length === 2 && result.logs[0].name === '2026-11-28.yaml', result);

// --- GitHub write ----------------------------------------------------------

const sha = 'a'.repeat(40);
context = writeContext({ operation: 'update', path: logPath, content: logText, message: 'Update log', sha });
ok('write update carries sha', context.body.sha === sha && context.previous_sha === undefined && context.date === '2026-11-29', context);
ok('write update requires sha', writeContext({ operation: 'update', path: logPath, content: logText, message: 'Update log' }).error_code === 'INVALID_INPUT');
ok('write create forbids sha', writeContext({ operation: 'create', path: logPath, content: logText, message: 'Add log', sha }).error_code === 'INVALID_INPUT');
ok('write rejects traversal', writeContext({ operation: 'create', path: '../x.yaml', content: logText, message: 'x' }).error_code === 'INVALID_INPUT');

const createContext = writeContext({ operation: 'create', path: logPath, content: logText, message: 'Add log' });
const updateContext = writeContext({ operation: 'update', path: logPath, content: logText, message: 'Update log', sha });
const okBody = { content: { sha: 'd'.repeat(40) }, commit: { html_url: 'https://github.com/x/y/commit/abc' } };

result = writeResponse({ statusCode: 201, body: okBody }, createContext);
ok('write create success', result.success && result.created === true && result.updated === false && result.sha === 'd'.repeat(40), result);

result = writeResponse({ statusCode: 200, body: okBody }, updateContext);
ok('write update success', result.success && result.updated === true && result.previous_sha === sha && result.commit_url === okBody.commit.html_url, result);

result = writeResponse({ statusCode: 409, body: { message: 'sha does not match' } }, updateContext);
ok('write 409 is conflict', !result.success && result.error_code === 'GITHUB_SHA_CONFLICT' && result.conflict === true && result.retryable === false, result);

result = writeResponse({ statusCode: 422, body: { message: 'sha already exists, use update' } }, createContext);
ok('write 422 create conflict', !result.success && result.error_code === 'GITHUB_SHA_CONFLICT' && result.conflict === true, result);

result = writeResponse({ statusCode: 500, body: {} }, createContext);
ok('write 500 is not blindly retryable', !result.success && result.error_code === 'GITHUB_NETWORK_ERROR' && result.retryable === false, result);

result = writeResponse({ error: 'ECONNRESET' }, updateContext);
ok('write transport error is not blindly retryable', !result.success && result.error_code === 'GITHUB_NETWORK_ERROR' && result.retryable === false, result);

// ---------------------------------------------------------------------------

if (failures.length === 0) {
  console.log(`${passed} passed, 0 failed`);
  process.exit(0);
}
for (const { name, detail } of failures) {
  console.log(`FAIL ${name}`);
  if (detail !== undefined) console.log(JSON.stringify(detail));
}
console.log(`${passed} passed, ${failures.length} failed`);
process.exit(1);
