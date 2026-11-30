# WeFiles UI reference

The base interface was adapted from the existing ../WeFiles/ project on
feature/wefiles-ui. The original project is unchanged, and the former
feature/reference-ui branch is retained as a checkpoint.

## Supplied branding

The local `fix/wefiles-branding` update uses the supplied `wefiles.svg` as
`static/brand/logo.svg`, preserving its paths, colors and proportions. Green
`#79D447` and yellow `#FFDA4D` define the visual palette, with dark outlines,
cream logo plates, green light-theme buttons/navigation, and yellow accents.
Dark mode uses neutral charcoal surfaces, gray navigation and light neutral
actions. The supplied logo retains its original colors in both themes. The
welcome card displays that SVG directly in place of its former folder badge.
Public headers use a compact logo at narrow widths.

The original branding update changed the logo, CSS, image dimensions and browser
theme color. The core completion described below extends that visual system
across the newly implemented workflows.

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
within the open folder. Private ownership and explicit shared access are enforced by the read selectors;
mutation selectors retain uploader/owner and Admin checks.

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

## SDD core workflow screens

The current interface adds shared-folder labels and visibility controls, required
folder selection before upload, original metadata and preview pages, file filters
and pagination, group chat with earlier-message navigation, Admin activity and
configuration screens, and Admin dashboard storage/activity panels. Member and
profile screens explain shared access without exposing private records or Admin
controls. New navigation links use the existing sidebar and brand assets.

The complete local suite passes 176 tests, with no skips; see the captured
[core test output](sdd-core-test-results.txt). Migration checks, Django checks,
static asset collection, dependency consistency and JavaScript syntax checks pass.
The browser access host remains unavailable. New desktop/mobile layouts, browser
JavaScript and keyboard behavior require direct browser review; no current
screenshots or hosted acceptance are claimed.


Local HTTP acceptance also passed using normal Django settings and local demo
accounts: login/logout, health, private/shared uploads, original metadata,
text/PNG previews, downloads, blocked unauthorized edits, chat update JSON and
Admin pages. See the captured [HTTP results](sdd-core-http-results.txt). These
checks exercised HTTP and templates; they do not establish browser JavaScript,
visual layout or hosted acceptance.


## Local asset cache correction

Development templates now use content-versioned URLs for project-owned styles,
scripts and brand assets. Their URLs change automatically when file bytes change,
so a browser cannot keep using an earlier green stylesheet through the same URL.
Production keeps Django's existing manifest-hashed URLs. The browser theme-color
metadata is neutral charcoal as well.

All 179 Django tests pass, including cache invalidation and production URL
regressions; see [the captured follow-up run](asset-cache-fix-test-results.txt).
Local HTTP checks verified that each page stylesheet URL contains the fingerprint
of the actual served bytes and includes the charcoal palette and neutral card
border. A direct browser rendering review remains unavailable.
