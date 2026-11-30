(() => {
  const feed = document.getElementById('chat-feed');
  if (!feed || feed.dataset.live !== 'true') return;
  const history = document.getElementById('chat-history');
  const status = document.getElementById('chat-status');
  const unread = document.getElementById('chat-new-messages');
  const older = document.getElementById('chat-older');
  let cursor = feed.dataset.cursor;
  let timer;
  let stopped = false;
  const scrollToLatest = () => {
    history.scrollTop = history.scrollHeight;
    unread.hidden = true;
  };
  unread.addEventListener('click', scrollToLatest);
  scrollToLatest();

  function append(records) {
    const nearBottom = history.scrollHeight - history.scrollTop - history.clientHeight < 100;
    for (const record of records) {
      cursor = record.id;
      if (document.getElementById(`message-${record.id}`)) continue;
      document.getElementById('chat-empty')?.remove();
      const item = document.createElement('li');
      item.id = `message-${record.id}`;
      item.dataset.messageId = record.id;
      item.className = 'chat-entry';
      if (record.sender_label === feed.dataset.user) item.classList.add('chat-entry-own');
      const meta = document.createElement('div');
      meta.className = 'chat-entry-meta';
      const sender = document.createElement('strong');
      sender.textContent = record.sender_label;
      const time = document.createElement('time');
      time.dateTime = record.created_at;
      time.textContent = new Date(record.created_at).toLocaleString();
      const body = document.createElement('p');
      body.textContent = record.body;
      meta.append(sender, time);
      item.append(meta, body);
      feed.append(item);
    }
    while (feed.children.length > 200) {
      feed.firstElementChild.remove();
      older.hidden = false;
      older.href = `?before=${feed.firstElementChild.dataset.messageId}`;
    }
    if (records.length) {
      if (nearBottom) scrollToLatest();
      else unread.hidden = false;
    }
  }

  async function poll() {
    if (stopped) return;
    try {
      if (!document.hidden) {
        const url = new URL(feed.dataset.updatesUrl, location.origin);
        url.searchParams.set('after', cursor);
        const response = await fetch(url, {credentials: 'same-origin', cache: 'no-store'});
        if (response.redirected || response.status === 401 || response.status === 403) {
          stopped = true;
          status.textContent = 'Your session ended. Sign in again to continue.';
          document.getElementById('chat-sign-in').hidden = false;
          return;
        }
        if (!response.ok) throw new Error('Updates unavailable');
        append((await response.json()).messages);
        status.textContent = 'Live updates';
      }
    } catch (_) {
      status.textContent = 'Connection lost. Trying to reconnect…';
    }
    if (!stopped) timer = setTimeout(poll, 3000);
  }
  window.addEventListener('pagehide', () => {stopped = true; clearTimeout(timer);});
  poll();
})();
