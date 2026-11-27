# WeFiles UI reference

The base interface was adapted from the existing ../WeFiles/ project on
feature/wefiles-ui. The original project is unchanged, and the former
feature/reference-ui branch is retained as a checkpoint.

## Current branding

The local `fix/wefiles-branding` update uses the supplied `wefiles.svg` as
`static/brand/logo.svg`, preserving its paths, colors and proportions. Green
`#79D447` and yellow `#FFDA4D` define the visual palette, with dark outlines,
cream logo plates, green primary buttons and navigation, and yellow accents.
Darker green text keeps light-theme links readable; both existing themes use
the same logo colors. Public headers use a compact logo at narrow widths.

This update changes the logo, CSS, image dimensions and browser theme color.
Views, routes, form fields, permissions, account approval, database models,
storage, JavaScript interactions and navigation destinations are unchanged.

## Reused assets

- static/brand/logo.svg: supplied vector logo, replacing the original asset.
- static/icons.svg: original icon sprite.
- static/css/tokens.css: updated light/dark palette and existing spacing variables.
- static/css/app.css and nojs.css: original responsive shell and component styles.
- static/js/theme.js and app.js: original theme preference, mobile menu, keyboard
  handling and form busy states.
- static/vendor/bootstrap/bootstrap.min.css with its original LICENSE.

The shared template tag helpers are adapted from core/templatetags/ui.py in the
reference project. Increment-specific styles live in static/css/vault.css.

## Adapted screens

- Dark sidebar, top bar, profile shortcut, active navigation and original logo.
- Member/Admin dashboards with scoped file/folder/storage statistics and recent
  files; the admin dashboard also shows recent accounts.
- Folder cards, compact file tables, full breadcrumbs, file details and forms.
- Centered registration/login cards, validation feedback and account settings.
- Mobile navigation, light/dark/system themes and a no-JavaScript navigation path.

All navigation points to implemented increment features. Profile initials use the
existing account fields. Search finds accessible filenames/descriptions and
folders; the workspace search includes nested folders, while folder search stays
within the open folder. All read paths keep the existing ownership/Admin rules.

## Original UI verification

56 Django tests pass on disposable local PostgreSQL, including regression checks
for scoped search and dashboard summaries. Chrome browser acceptance covers
registration validation, login/logout, folder/file CRUD, downloaded contents,
profile changes, search, role isolation, desktop/mobile layout, theme persistence,
Escape-key menu behavior and navigation with JavaScript disabled. Local preview
screenshots are in the ignored .test-artifacts/ folder.

Supabase, hosted Render acceptance and final submission evidence remain pending.

## Branding verification

The supplied SVG was rendered locally and checked against the copied paths and
attributes. The existing 119 Django tests pass on isolated local PostgreSQL.
CSS text/action/focus color pairs were checked for contrast in both themes, and
static asset collection was verified. A current browser layout/keyboard review
could not run because the browser access host is unavailable; the historical
browser checks above do not verify this branding update. No GitHub push or
deployment was performed.
