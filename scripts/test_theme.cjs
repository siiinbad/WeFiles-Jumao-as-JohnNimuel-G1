const {test} = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const vm = require('node:vm');
const source = readFileSync(new URL('../static/js/theme.js', `file://${__filename}`), 'utf8');

function browser({saved = null, dark = false, blocked = false, loading = false} = {}) {
  const handlers = {}, mediaHandlers = {}, buttonHandlers = {}, selectHandlers = {}, documentHandlers = {};
  const root = {dataset: {}, style: {}};
  const button = {setAttribute(k, v) { this[k] = v; }, addEventListener(k, fn) {buttonHandlers[k] = fn;}};
  const select = {value: '', addEventListener(k, fn) {selectHandlers[k] = fn;}};
  const media = {matches: dark, addEventListener(k, fn) {mediaHandlers[k] = fn;}};
  const storage = {value: saved, getItem() {if (blocked) throw Error(); return this.value;}, setItem(k, v) {if (blocked) throw Error(); this.value = v;}};
  const document = {documentElement: root, readyState: loading ? 'loading' : 'complete',
    querySelectorAll(selector) {return selector === '.theme-toggle' ? [button] : [select];},
    getElementById() {return null;}, addEventListener(k, fn) {documentHandlers[k] = fn;}};
  vm.runInNewContext(source, {document, localStorage: storage,
    window: {matchMedia() {return media;}, addEventListener(k, fn) {handlers[k] = fn;}}});
  return {root, button, select, storage, media,
    click() {buttonHandlers.click();}, ready() {documentHandlers.DOMContentLoaded();},
    choose(value) {select.value = value; selectHandlers.change();},
    system(value) {media.matches = value; mediaHandlers.change();},
    sync(value) {handlers.storage({key: 'wefiles-theme', newValue: value});}};
}
for (const dark of [false, true]) test(`first click changes system ${dark ? 'dark' : 'light'}`, () => {
  const b = browser({dark}); b.click(); assert.equal(b.root.dataset.bsTheme, dark ? 'light' : 'dark');
  b.click(); assert.equal(b.root.dataset.bsTheme, dark ? 'dark' : 'light');
});
test('saved preference survives navigation', () => {const b = browser(); b.click(); assert.equal(browser({saved: b.storage.value}).root.dataset.bsTheme, 'dark');});
test('storage failure still permits switching', () => {const b = browser({blocked: true}); b.click(); assert.equal(b.root.dataset.bsTheme, 'dark');});
test('invalid preferences follow device setting', () => {assert.equal(browser({saved: 'invalid', dark: true}).root.dataset.bsTheme, 'dark');});
test('device changes affect only system preference', () => {const b = browser(); b.system(true); assert.equal(b.root.dataset.bsTheme, 'dark'); b.choose('light'); b.system(true); assert.equal(b.root.dataset.bsTheme, 'light'); b.choose('system'); assert.equal(b.root.dataset.bsTheme, 'dark');});
test('other tabs synchronize controls and label', () => {const b = browser(); b.sync('dark'); assert.equal(b.select.value, 'dark'); assert.equal(b.button['aria-label'], 'Switch to light mode');});
test('head script binds after DOM is ready', () => {const b = browser({loading: true}); b.ready(); b.click(); assert.equal(b.root.dataset.bsTheme, 'dark');});
