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
  const mobileLayout = matchMedia('(max-width:1023px)');
  function syncNavigation() { if (sidebar) sidebar.inert = mobileLayout.matches && !sidebar.classList.contains('is-open'); }
  function closeMenu() { sidebar?.classList.remove('is-open'); menu?.setAttribute('aria-expanded', 'false'); syncNavigation(); }
  syncNavigation();
  mobileLayout.addEventListener('change', syncNavigation);
  menu?.addEventListener('click', () => {
    const open = sidebar.classList.toggle('is-open');
    menu.setAttribute('aria-expanded', String(open));
    syncNavigation();
    if (open) sidebar.querySelector('a')?.focus();
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && sidebar?.classList.contains('is-open')) { closeMenu(); menu.focus(); }
  });
  document.addEventListener('click', event => {
    if (sidebar?.classList.contains('is-open') && !sidebar.contains(event.target) && !menu.contains(event.target)) closeMenu();
  });
  document.addEventListener('submit', event => {
    const form = event.target;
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
