// Download buttons after a finished run: paths now include raw/ and
// processed/ segments, so links must encode each segment and prefer the
// processed (filtered) files over raw ones.
//
// Run with: node --test tests/ui/downloads.test.mjs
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

function grabConst(name) {
  const prefix = 'const ' + name + ' = ';
  const i = src.indexOf(prefix);
  assert.ok(i >= 0, 'const not found in app.js: ' + name);
  const start = i + prefix.length;
  const open = src[start];
  const close = open === '[' ? ']' : '}';
  let depth = 0;
  for (let k = start; k < src.length; k++) {
    if (src[k] === open) depth++;
    else if (src[k] === close && --depth === 0) {
      return 'globalThis.' + name + ' = ' + src.slice(start, k + 1) + ';';
    }
  }
  throw new Error('unbalanced braces while slicing: ' + name);
}

const els = {};
for (const id of ['dl-section', 'dl-btns']) {
  els[id] = { style: {}, innerHTML: '', hidden: false };
}
globalThis.document = { getElementById: id => els[id] ?? null };
globalThis.FILE_TYPE_ICONS = { xlsx: 'x', json: 'j', csv: 'c', html: 'h', dir: 'd' };

(0, eval)([
  grabConst('FILE_TYPE_ICONS'),
  grab('escapeHtml'),
  grab('fileIcon'),
  grab('fileDownloadHref'),
  grab('showDownloads'),
].join('\n'));

test('downloads encode path segments instead of turning / into %2F', () => {
  globalThis.showDownloads(['raw/raw_кафе_уфа.json'], ['json']);
  const html = els['dl-btns'].innerHTML;
  assert.match(html, /href="\/download\/raw\/raw_/);
  assert.doesNotMatch(html, /%2F/i);
  assert.match(html, /raw_кафе_уфа\.json/);
});

test('a finished run offers processed files, not the raw duplicates', () => {
  globalThis.showDownloads([
    'raw/raw_кафе_уфа.json',
    'raw/raw_кафе_уфа.xlsx',
    'processed/json/кафе_уфа_filtered.json',
    'processed/excel/кафе_уфа_filtered.xlsx',
  ], ['json', 'xlsx']);
  const html = els['dl-btns'].innerHTML;
  assert.match(html, /href="\/download\/processed\/json\/[^"]+\.json"/);
  assert.match(html, /href="\/download\/processed\/excel\/[^"]+\.xlsx"/);
  assert.doesNotMatch(html, /raw_кафе/);
  assert.doesNotMatch(html, /%2F/i);
  // В подписи — только имя файла, полный путь остаётся в title.
  assert.match(html, /<\/svg> кафе_уфа_filtered\.json</);
  assert.match(html, /title="processed\/json\/кафе_уфа_filtered\.json"/);
});

test('a stopped run without processed files still offers raw files', () => {
  globalThis.showDownloads(['raw/raw_кафе_уфа.json'], ['json']);
  assert.match(els['dl-btns'].innerHTML, /href="\/download\/raw\/raw_/);
});

test('internal and disabled-format files stay out of downloads', () => {
  globalThis.showDownloads([
    '_results_for_frontend.json',
    'processed/json/run_filtered.json',
    'processed/excel/run_filtered.xlsx',
  ], ['json']);
  const html = els['dl-btns'].innerHTML;
  assert.match(html, /run_filtered\.json/);
  assert.doesNotMatch(html, /_results_for_frontend/);
  assert.doesNotMatch(html, /run_filtered\.xlsx/);
});
