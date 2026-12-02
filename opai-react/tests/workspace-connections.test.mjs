import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const src = path => readFileSync(new URL('../src/'+path, import.meta.url),'utf8');
test('the three menu items navigate to registered pages, without green readiness ticks', () => {
  const menu = src('menu/MenuNav.jsx');
  const page = src('menu/MenuPage.jsx');
  const routes = src('main.jsx');
  for (const [id, href] of [['graph','/knowledge-graph'],['research','/research'],['radar','/radar']]) {
    assert.match(menu, new RegExp(`id: '${id}'.*href: '${href}'`));
    assert.ok(page.match(/const LIVE = new Set\((.*?)\);/s)?.[1].includes(`'${id}'`));
    assert.ok(routes.includes(`'${href}': { Page:`));
  }
  assert.ok(!menu.includes('mnav-ready'));
  assert.ok(!src('menu/menuNav.css').includes('.mnav-ready'));
});
test('workspace screens use authenticated APIs and do not use generic radar save or browser mentor catalog', () => {
  for(const path of ['graph/GraphPage.jsx','research/ResearchPage.jsx','radar/RadarPage.jsx']) assert.ok(src(path).includes('workspaceApi as api'));
  assert.ok(src('graph/GraphPage.jsx').includes("api('/knowledge-graph')"));
  assert.ok(src('research/ResearchPage.jsx').includes("api('/research/professors?"));
  assert.ok(!src('research/ResearchPage.jsx').includes('PROFS.filter'));
  assert.ok(src('radar/RadarPage.jsx').includes("api('/radar/shortlist'"));
  assert.ok(src('lib/workspaceApi.js').includes("from './api.js'"));
});
