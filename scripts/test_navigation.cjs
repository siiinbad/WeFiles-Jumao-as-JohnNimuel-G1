const {test} = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const vm = require('node:vm');
const source = readFileSync(new URL('../static/js/app.js', `file://${__filename}`), 'utf8');

function browser({saved = null, mobile = false, blocked = false, anonymous = false} = {}) {
  let document;
  const events = {}, windowEvents = {}, mediaEvents = {};
  function element() {
    const classes = new Set();
    return {
      events: {}, attrs: {},
      classList: {
        contains: name => classes.has(name),
        remove: name => classes.delete(name),
        toggle(name, force = !classes.has(name)) { if (force) classes.add(name); else classes.delete(name); return force; },
      },
      addEventListener(name, fn) { this.events[name] = fn; },
      setAttribute(name, value) { this.attrs[name] = value; },
      getAttribute(name) { return this.attrs[name]; },
      removeAttribute(name) { delete this.attrs[name]; if (name === 'title') delete this.title; },
      focus() { document.activeElement = this; },
    };
  }
  const root = element(), menu = element(), toggle = element(), sidebar = element(), link = element();
  link.querySelector = () => ({textContent: 'Group chat'});
  sidebar.querySelectorAll = () => [link];
  sidebar.querySelector = () => link;
  sidebar.contains = target => target === sidebar || target === link;
  menu.contains = target => target === menu;
  const storage = {
    value: saved,
    getItem() { if (blocked) throw Error('Blocked'); return this.value; },
    setItem(key, value) { if (blocked) throw Error('Blocked'); this.value = value; },
  };
  const media = {matches: mobile, addEventListener(name, fn) { mediaEvents[name] = fn; }};
  document = {
    documentElement: root, body: {addEventListener() {}},
    getElementById(id) { return anonymous ? null : {'navigation': sidebar, 'menu-toggle': menu, 'sidebar-toggle': toggle}[id]; },
    querySelectorAll() { return []; },
    addEventListener(name, fn) { events[name] = fn; },
  };
  vm.runInNewContext(source, {document, localStorage: storage, matchMedia: () => media,
    window: {addEventListener(name, fn) { windowEvents[name] = fn; }}});
  return {root, sidebar, toggle, menu, link, storage, document,
    minimize() { toggle.events.click(); },
    open() { menu.events.click(); },
    escape() { events.keydown({key: 'Escape'}); },
    outside() { events.click({target: {}}); },
    resize(value) { media.matches = value; mediaEvents.change(); },
    sync(value, key = 'wefiles-sidebar-collapsed') { windowEvents.storage({key, newValue: value}); },
  };
}

test('desktop sidebar minimizes and expands with matching accessible labels', () => {
  const b = browser();
  assert.equal(b.toggle.hidden, false);
  b.minimize();
  assert.equal(b.root.classList.contains('sidebar-collapsed'), true);
  assert.equal(b.toggle.attrs['aria-expanded'], 'false');
  assert.equal(b.toggle.attrs['aria-label'], 'Expand sidebar');
  assert.equal(b.link.title, 'Group chat');
  b.minimize();
  assert.equal(b.root.classList.contains('sidebar-collapsed'), false);
  assert.equal(b.toggle.attrs['aria-label'], 'Minimize sidebar');
});
test('sidebar preference survives a new page', () => {
  const b = browser(); b.minimize();
  assert.equal(browser({saved: b.storage.value}).root.classList.contains('sidebar-collapsed'), true);
});
test('blocked storage still allows minimizing and restoring the sidebar', () => {
  const b = browser({blocked: true}); b.minimize();
  assert.equal(b.toggle.attrs['aria-expanded'], 'false');
  b.minimize(); assert.equal(b.toggle.attrs['aria-expanded'], 'true');
});
test('invalid saved preference starts expanded', () => {
  assert.equal(browser({saved: 'invalid'}).root.classList.contains('sidebar-collapsed'), false);
});
test('mobile drawer keeps focus and Escape behavior with a saved desktop preference', () => {
  const b = browser({mobile: true, saved: 'true'});
  assert.equal(b.toggle.hidden, true);
  assert.equal(b.sidebar.inert, true);
  b.open(); assert.equal(b.sidebar.inert, false); assert.equal(b.document.activeElement, b.link);
  b.escape(); assert.equal(b.sidebar.inert, true); assert.equal(b.document.activeElement, b.menu);
  b.open(); b.outside(); assert.equal(b.sidebar.inert, true);
});
test('resizing closes the mobile drawer without forgetting the desktop preference', () => {
  const b = browser({mobile: true, saved: 'true'}); b.open(); b.resize(false);
  assert.equal(b.sidebar.classList.contains('is-open'), false);
  assert.equal(b.sidebar.inert, false); assert.equal(b.toggle.hidden, false);
  assert.equal(b.root.classList.contains('sidebar-collapsed'), true);
  b.link.focus(); b.resize(true);
  assert.equal(b.sidebar.inert, true); assert.equal(b.document.activeElement, b.menu);
});
test('other tabs and cleared storage synchronize the sidebar preference', () => {
  const b = browser(); b.sync('true'); assert.equal(b.toggle.attrs['aria-expanded'], 'false');
  b.sync(null, null); assert.equal(b.toggle.attrs['aria-expanded'], 'true');
  b.sync('true', 'unrelated'); assert.equal(b.toggle.attrs['aria-expanded'], 'true');
});
test('public pages initialize without sidebar controls', () => { assert.doesNotThrow(() => browser({anonymous: true})); });
