(() => {
  const root = document.documentElement;
  const key = 'wefiles-theme';
  const choices = ['system', 'light', 'dark'];
  const media = window.matchMedia?.('(prefers-color-scheme: dark)');
  let preference = 'system';
  const normalize = value => choices.includes(value) ? value : 'system';
  try { preference = normalize(localStorage.getItem(key)); } catch (_) { /* Optional storage. */ }
  function apply(value, persist = false) {
    preference = normalize(value);
    const theme = preference === 'system' ? (media?.matches ? 'dark' : 'light') : preference;
    root.dataset.themePreference = preference;
    root.dataset.bsTheme = theme;
    root.style.colorScheme = theme;
    if (persist) {
      try { localStorage.setItem(key, preference); } catch (_) { /* Still update this page. */ }
    }
    document.querySelectorAll('.theme-toggle').forEach(button => {
      const label = `Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`;
      button.title = label;
      button.setAttribute('aria-label', label);
      button.setAttribute('aria-pressed', String(theme === 'dark'));
    });
    document.querySelectorAll('select[data-theme-preference]').forEach(control => { control.value = preference; });
  }
  apply(preference);
  const systemChanged = () => { if (preference === 'system') apply(preference); };
  if (media?.addEventListener) media.addEventListener('change', systemChanged);
  else media?.addListener?.(systemChanged);
  window.addEventListener('storage', event => {
    if (event.key === key || event.key === null) apply(event.newValue);
  });
  function bind() {
    apply(preference);
    document.querySelectorAll('.theme-toggle').forEach(button => button.addEventListener('click', () => {
      apply(root.dataset.bsTheme === 'dark' ? 'light' : 'dark', true);
      const status = document.getElementById('action-status');
      if (status) status.textContent = `Color theme: ${preference}.`;
    }));
    document.querySelectorAll('select[data-theme-preference]').forEach(control => {
      control.addEventListener('change', () => apply(control.value, true));
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', bind, {once: true});
  else bind();
})();
