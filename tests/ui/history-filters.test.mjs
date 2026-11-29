// UI unit test: the history list filters by category, status, city and day.
// All four conditions compose; an empty value must not narrow anything.
//
// Run with: node --test "tests/ui/history-filters.test.mjs"
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import { readAppSrc } from './_src.mjs';

const root = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const src = readAppSrc(root);

function grab(name) {
  const i = src.indexOf('function ' + name + '(');
  assert.ok(i >= 0, 'function not found in app.js: ' + name);
  let depth = 0;
  const body = src.indexOf('{', i);
  for (let k = body; k < src.length; k++) {
    if (src[k] === '{') depth++;
    else if (src[k] === '}') { depth--; if (!depth) return src.slice(i, k + 1); }
  }
  throw new Error('unbalanced braces while slicing: ' + name);
}

// The filter functions close over module-level state; reproduce it in a small
// sandbox instead of loading the whole page (which needs the real DOM).
(0, eval)(`
let _historyCache = [];
let _historySearch = '';
let _historyStatus = '';
let _historyCity = '';
let _historyDate = '';
${grab('_historyDayKey')}
${grab('_historyMatches')}
globalThis.__setFilters = (q, s, c, d) => {
  _historySearch = q;
  _historyStatus = s;
  _historyCity = c;
  _historyDate = d;
};
globalThis.__matches = entry => _historyMatches(entry);
globalThis.__dayKey = ts => _historyDayKey(ts);
`);

const day = new Date(2026, 10, 1, 16, 30).getTime() / 1000;
const entries = [
  { status: 'completed', timestamp: day, cities: ['Ярославль', 'Уфа'], queries: ['автомойка'] },
  { status: 'stopped', timestamp: day + 86400, cities: ['Уфа'], queries: ['кафе'] },
  { status: 'paused', timestamp: day + 2 * 86400, cities: ['Казань'], queries: ['стоматология'] },
];

function shown(q = '', status = '', city = '', date = '') {
  globalThis.__setFilters(q, status, city, date);
  return entries.filter(globalThis.__matches);
}

test('пустые фильтры показывают все прогоны', () => {
  assert.equal(shown().length, 3);
});

test('поиск по категории не зависит от регистра', () => {
  assert.deepEqual(shown('КАФЕ').map(e => e.status), ['stopped']);
});

test('статус оставляет только выбранный', () => {
  assert.deepEqual(shown('', 'completed').map(e => e.status), ['completed']);
  assert.deepEqual(shown('', 'paused').map(e => e.status), ['paused']);
});

test('город совпадает точно и может быть не первым в списке', () => {
  assert.deepEqual(shown('', '', 'Уфа').map(e => e.status), ['completed', 'stopped']);
  assert.deepEqual(shown('', '', 'Казань').map(e => e.status), ['paused']);
});

test('дата — локальный день запуска, а не сутки UTC', () => {
  assert.equal(globalThis.__dayKey(day), '2026-11-01');
  assert.deepEqual(shown('', '', '', '2026-11-01').map(e => e.status), ['completed']);
  assert.deepEqual(shown('', '', '', '2026-11-02').map(e => e.status), ['stopped']);
});

test('фильтры складываются, а не заменяют друг друга', () => {
  assert.deepEqual(
    shown('автомойка', 'completed', 'Уфа', '2026-11-01').map(e => e.status),
    ['completed'],
  );
  assert.equal(shown('кафе', 'completed', 'Уфа', '2026-11-01').length, 0);
});

test('битая или пустая метка времени не совпадает с датой', () => {
  assert.equal(globalThis.__dayKey(0), '');
  assert.equal(globalThis.__dayKey('bad'), '');
  assert.equal(shown('', '', '', '2026-11-01').length, 1);
});
