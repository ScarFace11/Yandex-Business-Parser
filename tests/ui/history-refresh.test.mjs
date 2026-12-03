// UI unit test: after a run finishes, the open «История» tab refreshes itself.
// The server writes the history entry before it sends `done`, so waiting for
// the user to switch tabs leaves a stale list (with the new run missing).
//
// Run with: node --test "tests/ui/history-refresh.test.mjs"
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import { readAppSrc } from './_src.mjs';

const root = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const src = readAppSrc(root);

// Slice a full function (balanced braces) from the production bundle.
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

const calls = { history: [], files: [] };
globalThis.loadHistory = opts => calls.history.push(opts);
globalThis.loadFilesPanel = force => calls.files.push(force);
globalThis._historySubTab = 'runs';

(0, eval)(grab('refreshHistoryAfterRun'));

function reset() {
  calls.history = [];
  calls.files = [];
  globalThis._historySubTab = 'runs';
}

test('после прогона история перечитывается без «Загрузки…»', () => {
  reset();
  globalThis.refreshHistoryAfterRun();
  assert.deepEqual(calls.history, [{ silent: true }]);
  assert.deepEqual(calls.files, [], 'вид «Поиски» не грузит скрытые файлы');
});

test('открытый вид «Файлы» тоже получает свежий список', () => {
  reset();
  globalThis._historySubTab = 'files';
  globalThis.refreshHistoryAfterRun();
  assert.deepEqual(calls.history, [{ silent: true }]);
  assert.deepEqual(calls.files, [true], 'force=true: файлы перечитываются, а не берутся из кэша');
});

test('завершение поиска вызывает обновление и не уводит с открытой истории', () => {
  const done = grab('onRunDone');
  assert.match(done, /refreshHistoryAfterRun\(\)/,
    'onRunDone должен обновить историю сразу');
  assert.match(done, /if \(!historyOpen\) showTab\('table'\)/,
    'открытая «История» должна остаться на экране');
  assert.match(done, /msg\.error/, 'падение прогона должно читаться из done');
  assert.match(done, /setStatus\(failed \? 'error'/, 'падение не должно выглядеть как «Готово»');
  assert.match(done, /!failed && !stopped/,
    'уведомление «поиск завершён» не шлётся при ошибке');
});
