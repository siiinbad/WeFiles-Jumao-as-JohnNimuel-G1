(() => {
  const shell = document.getElementById('floating-chat');
  if (!shell) return;
  const panel = document.getElementById('chat-window');
  const toggle = document.getElementById('chat-window-toggle');
  const minimize = document.getElementById('chat-window-minimize');
  const feed = document.getElementById('chat-window-feed');
  const history = document.getElementById('chat-window-history');
  const empty = document.getElementById('chat-window-empty');
  const latest = document.getElementById('chat-window-latest');
  const status = document.getElementById('chat-window-status');
  const retry = document.getElementById('chat-window-retry');
  const signIn = document.getElementById('chat-window-sign-in');
  const form = document.getElementById('chat-window-form');
  const body = document.getElementById('chat-window-body');
  const send = document.getElementById('chat-window-send');
  const desktop = matchMedia('(min-width:1024px)');
  const preference = `wefiles-chat-open:${shell.dataset.userId}`;
  const ids = new Set();
  let opened = false, loaded = false, ended = false, sending = false;
  let cursor = '0', submission = null, timer, readController, epoch = 0, composeNotice = '';
  try { opened = sessionStorage.getItem(preference) === 'true'; } catch {}
  const canRead = () => opened && desktop.matches && !document.hidden && !ended;
  const showStatus = text => { status.textContent = composeNotice || text; };
  function pauseReads() {
    clearTimeout(timer);
    epoch++;
    readController?.abort();
    readController = null;
  }
  function scrollToLatest() { history.scrollTop = history.scrollHeight; latest.hidden = true; }
  latest.addEventListener('click', scrollToLatest);
  function append(records, advance = true) {
    const nearBottom = history.scrollHeight - history.scrollTop - history.clientHeight < 80;
    for (const record of records) {
      if (advance) cursor = record.id;
      if (ids.has(record.id)) continue;
      ids.add(record.id);
      const item = document.createElement('li');
      item.dataset.messageId = record.id;
      item.className = 'chat-window-message';
      if (record.sender_label === shell.dataset.user) item.classList.add('is-own');
      const meta = document.createElement('div');
      const sender = document.createElement('strong');
      sender.textContent = record.sender_label;
      const time = document.createElement('time');
      time.dateTime = record.created_at;
      time.textContent = new Date(record.created_at).toLocaleTimeString([], {hour: '2-digit', minute: '2-digit'});
      const text = document.createElement('p');
      text.textContent = record.body;
      meta.append(sender, time);
      item.append(meta, text);
      // A sent reply may arrive before another member's polled messages.
      const before = [...feed.children].find(child => BigInt(child.dataset.messageId) > BigInt(record.id));
      feed.insertBefore(item, before || null);
    }
    while (feed.children.length > 100) { ids.delete(feed.firstElementChild.dataset.messageId); feed.firstElementChild.remove(); }
    empty.hidden = feed.children.length !== 0;
    if (records.length) { if (nearBottom) scrollToLatest(); else latest.hidden = false; }
  }
  function sessionEnded() {
    ended = true;
    pauseReads();
    composeNotice = '';
    showStatus('Your session ended. Sign in again to continue.');
    signIn.hidden = false;
    retry.hidden = true;
    body.disabled = true;
    send.disabled = true;
  }
  async function read(url) {
    const controller = new AbortController();
    const generation = epoch;
    readController = controller;
    const timeout = setTimeout(() => controller.abort(), 12000);
    try {
      const response = await fetch(url, {credentials: 'same-origin', cache: 'no-store', signal: controller.signal});
      if (generation !== epoch) return null;
      if (response.redirected || response.status === 401 || response.status === 403) { sessionEnded(); return null; }
      if (!response.ok) throw Error('Chat unavailable');
      const data = await response.json();
      return generation === epoch ? data : null;
    } finally { clearTimeout(timeout); if (readController === controller) readController = null; }
  }
  function schedule(delay = 3000) { clearTimeout(timer); if (canRead()) timer = setTimeout(poll, delay); }
  async function load() {
    if (!canRead() || readController) return;
    showStatus('Loading conversation...');
    try {
      const data = await read(shell.dataset.windowUrl);
      if (!data || !canRead()) return;
      feed.replaceChildren(); ids.clear(); cursor = '0';
      append(data.messages);
      // Retain an unconfirmed send's token when reconnecting.
      submission ||= data.submission_id;
      loaded = true;
      send.disabled = sending;
      retry.hidden = true;
      showStatus('Live updates');
      scrollToLatest();
    } catch (_) {
      if (canRead()) { showStatus('Chat is unavailable. Try again.'); retry.hidden = false; }
    } finally { if (loaded) schedule(); }
  }
  async function poll() {
    if (!canRead() || readController) return;
    try {
      const url = new URL(shell.dataset.updatesUrl, location.origin);
      url.searchParams.set('after', cursor);
      const data = await read(url);
      if (!data || !canRead()) return;
      append(data.messages);
      showStatus('Live updates'); retry.hidden = true;
      if (data.messages.length === 100) { schedule(100); return; }
    } catch (_) {
      if (canRead()) { showStatus('Connection lost. Trying to reconnect...'); retry.hidden = false; }
    }
    schedule();
  }
  function syncWindow(focus = false) {
    shell.hidden = !desktop.matches;
    panel.hidden = !opened || !desktop.matches;
    toggle.setAttribute('aria-expanded', String(!panel.hidden));
    toggle.setAttribute('aria-label', panel.hidden ? 'Open group chat window' : 'Minimize group chat window');
    pauseReads();
    if (canRead()) { if (loaded) poll(); else load(); }
    if (focus && !panel.hidden) body.focus();
  }
  function setOpen(value) {
    opened = value;
    try { sessionStorage.setItem(preference, String(value)); } catch {}
    syncWindow(value);
    if (!value) toggle.focus();
  }
  toggle.addEventListener('click', () => setOpen(!opened));
  minimize.addEventListener('click', () => setOpen(false));
  panel.addEventListener('keydown', event => { if (event.key === 'Escape') { event.preventDefault(); setOpen(false); } });
  retry.addEventListener('click', () => { pauseReads(); load(); });
  desktop.addEventListener('change', () => syncWindow());
  document.addEventListener('visibilitychange', () => syncWindow());
  window.addEventListener('pagehide', pauseReads);
  window.addEventListener('pageshow', event => { if (event.persisted) syncWindow(); });
  form.addEventListener('submit', async event => {
    event.preventDefault();
    if (sending || ended || !loaded) return;
    composeNotice = '';
    if (!body.value.trim()) { composeNotice = 'Enter a message before sending.'; showStatus(''); body.focus(); return; }
    const data = new FormData(form);
    data.set('submission_id', submission);
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 15000);
    sending = true; body.disabled = true; send.disabled = true;
    form.setAttribute('aria-busy', 'true');
    showStatus('Sending message...');
    try {
      const response = await fetch(form.action, {method: 'POST', credentials: 'same-origin', cache: 'no-store', body: data, signal: controller.signal});
      if (response.redirected || response.status === 401 || response.status === 403) { sessionEnded(); return; }
      if (!response.ok && response.status !== 400) throw Error('Send unavailable');
      const result = await response.json();
      if (!response.ok) {
        composeNotice = Object.values(result.errors || {}).flat().map(error => error.message).join(' ') || 'Check your message and try again.';
        showStatus(''); return;
      }
      append([result.message], false);
      submission = result.submission_id;
      body.value = '';
      showStatus('Message sent.');
      scrollToLatest();
    } catch (_) {
      composeNotice = 'Message could not be confirmed. Press Send to retry.';
      showStatus('');
    } finally {
      clearTimeout(timeout);
      sending = false;
      body.disabled = ended; send.disabled = ended || !loaded;
      form.removeAttribute('aria-busy');
    }
  });
  syncWindow();
})();
