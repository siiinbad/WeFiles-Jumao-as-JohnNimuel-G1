(() => {
  const badge = document.querySelector('[data-notification-count]');
  if (!badge) return;
  let stopped = false, timer;
  async function refresh() {
    if (stopped) return;
    if (!document.hidden) {
      try {
        const response = await fetch(badge.dataset.unreadUrl, {credentials: 'same-origin', cache: 'no-store'});
        if (response.redirected || response.status === 401 || response.status === 403) {stopped = true; return;}
        if (response.ok) {
          const {unread} = await response.json();
          badge.textContent = String(unread);
          badge.hidden = unread === 0;
          badge.parentElement.setAttribute('aria-label', `Notifications, ${unread} unread`);
        }
      } catch (_) { /* Keep normal navigation available while offline. */ }
    }
    if (!stopped) timer = setTimeout(refresh, 5000);
  }
  window.addEventListener('pagehide', () => {stopped = true; clearTimeout(timer);});
  window.addEventListener('pageshow', () => {stopped = false; clearTimeout(timer); refresh();});
})();
