import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile, readdir } from 'node:fs/promises';
import test from 'node:test';

const read = name => readFile(new URL('../' + name, import.meta.url), 'utf8');
const [home, table, catalog] = await Promise.all(
  ['index.html', 'post-index.html', 'assets/gallery.json'].map(read)
);
const cases = JSON.parse(catalog);
const rows = [...table.matchAll(/class="post-gid"><strong>([A-Z]\d+)<\/strong>[\s\S]*?class="post-rank"><span class="badge-rank rank-(\d)"/g)];

test('Appendix C links and lazy-loads the same version of the complete post index', () => {
  const version = createHash('sha256').update(table).digest('hex').slice(0, 12);
  const src = 'post-index.html?v=' + version;
  assert.ok(home.includes('href="' + src + '"'));
  assert.ok(home.includes('src="' + src + '" loading="lazy"'));
  assert.ok(!home.includes('class="post-gid"'));
  assert.ok(home.includes('Table <a href="#tab:index"'));
  assert.ok(home.includes('lists ' + rows.length + ' posts grouped into'));
});

test('All posts map to archive cases with the same rank, including follow-ups', () => {
  const ranks = new Map(cases.map(c => [c.id, c.rank_num]));
  assert.ok(rows.length > 0);
  assert.equal(ranks.size, cases.length);
  assert.deepEqual(new Set(rows.map(row => row[1])), new Set(ranks.keys()));
  for (const [, id, rank] of rows) assert.equal(ranks.get(id), Number(rank), id);
});

test('Appendix rank counts match the case archive', () => {
  const intro = home.split('id="app:cases">')[1].split('class="gallery-callout-panel"')[0];
  const counts = [...intro.replace(/\s+/g, ' ').matchAll(/\((\d+) cases\)/g)].map(m => Number(m[1]));
  assert.deepEqual(counts, [1, 2, 3].map(rank => cases.filter(c => c.rank_num === rank).length));
});

test('README and benchmark controls match the full table and the GPT-6.3 subset', async () => {
  const readme = await read('README.md');
  const evaluations = [...home.matchAll(/<tr data-gpt63="([01])">/g)];
  const reported = evaluations.filter(row => row[1] === '1').length;
  assert.ok(reported > 0 && reported < evaluations.length);
  assert.ok(readme.includes('[Compare ' + evaluations.length + ' evaluations]'));
  assert.ok(readme.includes('shows ' + reported + ' entries with reported results for GPT-6.3 Astra'));
  assert.ok(home.includes('GPT-6.3 results <b>' + reported + '</b>'));
  assert.ok(home.includes('id="bench-status" aria-live="polite">' + evaluations.length + ' evaluations'));
});

test('Every paper panel has a local image matching its archive case', async () => {
  const files = new Set(await readdir(new URL('../assets/panels/', import.meta.url)));
  const caseIds = new Set(cases.map(c => c.id));
  const cards = [...home.matchAll(/class="gallery-tile-card"[^>]*onclick="openArchiveCase\('([A-Z]\d+)'[^>]*>\s*<div[^>]*>\s*(<img\b[^>]+>)/g)];
  assert.ok(cards.length > 0);
  assert.equal(cards.length, home.match(/class="gallery-tile-card"/g).length);
  for (const [, id, img] of cards) {
    assert.ok(caseIds.has(id), id);
    const file = img.match(/\bsrc="assets\/panels\/([^"/]+)"/)?.[1];
    assert.ok(files.has(file), 'Missing panel image for ' + id);
    assert.equal(file.split('.')[0], id.toLowerCase());
    assert.ok(img.includes('alt="' + id + ': '), id);
    assert.match(img, /\bwidth="[1-9]\d*"/);
    assert.match(img, /\bheight="[1-9]\d*"/);
  }
});
