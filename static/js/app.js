(() => {
  document.querySelectorAll('input[type=file][data-max-bytes]').forEach(input => {
    input.addEventListener('change', () => {
      const limit = Number(input.dataset.maxBytes);
      input.setCustomValidity(input.files[0]?.size > limit ? `Choose a file smaller than ${Math.floor(limit / 1048576)} MiB.` : '');
      input.reportValidity();
    });
  });
  const menu = document.getElementById('menu-toggle');
  const sidebar = document.getElementById('navigation');
  const sidebarToggle = document.getElementById('sidebar-toggle');
  const logoutDialog = document.getElementById('logout-confirmation');
  const logoutCancel = document.getElementById('logout-cancel');
  let logoutTrigger;
  logoutCancel?.addEventListener('click', () => logoutDialog.close());
  logoutDialog?.addEventListener('close', () => logoutTrigger?.focus());
  const mobileLayout = matchMedia('(max-width:1023px)');
  const sidebarPreference = 'wefiles-sidebar-collapsed';
  function setSidebarCollapsed(collapsed) {
    if (!sidebar || !sidebarToggle) return;
    document.documentElement.classList.toggle('sidebar-collapsed', collapsed);
    sidebarToggle.setAttribute('aria-expanded', String(!collapsed));
    const label = collapsed ? 'Expand sidebar' : 'Minimize sidebar';
    sidebarToggle.setAttribute('aria-label', label);
    sidebarToggle.title = label;
    sidebar.querySelectorAll('.nav-item, .logout-button, .profile-link').forEach(item => {
      const name = item.querySelector('.nav-label')?.textContent.trim() || item.getAttribute('aria-label');
      if (collapsed && name) item.title = name;
      else item.removeAttribute('title');
    });
  }
  let savedSidebar = false;
  try { savedSidebar = localStorage.getItem(sidebarPreference) === 'true'; } catch {}
  setSidebarCollapsed(savedSidebar);
  sidebarToggle?.addEventListener('click', () => {
    const collapsed = !document.documentElement.classList.contains('sidebar-collapsed');
    setSidebarCollapsed(collapsed);
    try { localStorage.setItem(sidebarPreference, String(collapsed)); } catch {}
  });
  window.addEventListener('storage', event => {
    if (event.key === sidebarPreference || event.key === null) setSidebarCollapsed(event.newValue === 'true');
  });
  function syncNavigation() {
    if (sidebar) sidebar.inert = mobileLayout.matches && !sidebar.classList.contains('is-open');
    if (sidebarToggle) sidebarToggle.hidden = mobileLayout.matches;
  }
  function closeMenu() { sidebar?.classList.remove('is-open'); menu?.setAttribute('aria-expanded', 'false'); syncNavigation(); }
  syncNavigation();
  mobileLayout.addEventListener('change', () => {
    closeMenu();
    if (mobileLayout.matches && sidebar?.contains(document.activeElement)) menu?.focus();
  });
  menu?.addEventListener('click', () => {
    const open = sidebar.classList.toggle('is-open');
    menu.setAttribute('aria-expanded', String(open));
    syncNavigation();
    if (open) sidebar.querySelector('a')?.focus();
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && !logoutDialog?.open && sidebar?.classList.contains('is-open')) { closeMenu(); menu.focus(); }
  });
  document.addEventListener('click', event => {
    if (event.target.closest?.('dialog')) return;
    if (sidebar?.classList.contains('is-open') && !sidebar.contains(event.target) && !menu.contains(event.target)) closeMenu();
  });
  document.addEventListener('submit', event => {
    const form = event.target;
    if (form.matches('[data-logout-confirm]') && typeof logoutDialog?.showModal === 'function') {
      event.preventDefault();
      logoutTrigger = event.submitter || form.querySelector('button');
      if (!logoutDialog.open) logoutDialog.showModal();
      logoutCancel?.focus();
      return;
    }
    if (form.matches('[data-busy]')) {
      if (form.classList.contains('is-busy')) { event.preventDefault(); return; }
      form.classList.add('is-busy');
      form.setAttribute('aria-busy', 'true');
      form.querySelectorAll('button[type=submit]').forEach(button => { button.disabled = true; });
    }
  });
  window.addEventListener('pageshow', () => document.querySelectorAll('form.is-busy').forEach(form => {
    form.classList.remove('is-busy'); form.removeAttribute('aria-busy');
    form.querySelectorAll('button[type=submit]').forEach(button => { button.disabled = false; });
  }));
  function showRequestError() {
    const error = document.getElementById('action-error');
    if (error) {
      error.hidden = false;
      error.textContent = 'That update could not be completed. Please refresh the page and try again.';
    }
  }
  document.body.addEventListener('htmx:responseError', showRequestError);
  document.body.addEventListener('htmx:sendError', showRequestError);
})();
