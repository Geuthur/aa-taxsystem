# Changelog

## [In Development] - Unreleased

<!--
> [!NOTE]
>

> [!TIP]
>

> [!IMPORTANT]
>

> [!WARNING]
>

> [!CAUTION]
>

Section Order:

### Added
### Fixed
### Changed
### Removed
-->

<!-- Your changes go here -->

### Fixed

- Development dependencies: `minimatch` 11.0.10 → 11.0.31 in both lockfiles (Dependabot alert GHSA-p9q2-3w37-w9wr, CPU DoS); the app itself is not affected
- Development dependencies: `js-yaml` 4.3.2 → 4.3.3 in the frontend lockfile (Dependabot alert GHSA-2xrw-5p2q-h55j, resource consumption); the app itself is not affected

## [5.8.0] - 2026-12-30

### Changed

- Finance report: the selected period applies to all income, expense, tax and division figures, every figure shows whether it covers the period or the current state

## [5.7.2] - 2026-12-27

### Fixed

- Tax Accounts and Members: character name and "Pending" badge stay on one line

### Changed

- ESI compatibility date raised to `2026-11-19`, wallet journals with `campaign_objective_isk_reward_tax` no longer fail validation
- The translation scanner strips TypeScript with Vite; the unmaintained `i18next-scanner-typescript` is removed
- CI: pull requests test the required combinations and Python 3.14 (6 jobs instead of 17); all combinations, Alliance Auth 6 and the migration check run weekly, by hand and in release pull requests
- Ruff replaces flake8, isort, black, pyupgrade, yesqa, black-disable-checker, pygrep-hooks and the pre-commit hooks `check-ast`, `debug-statements` and `check-builtin-literals`; `.flake8` and `.isort.cfg` move to `.ruff.toml`; pylint runs on all CPU cores (`--jobs=0`)

## [5.7.1] - 2026-12-20

### Fixed

- Pages fit on phones: they no longer keep a minimum width of 640px
- Dark blue buttons have readable text in the light theme

### Changed

- Frontend: aa-geuthur-react 2.1.0, more contrast for small texts, tables can be sorted with the keyboard, button styles come from the package

## [5.7.0] - 2026-12-20

### Changed

- Frontend: aa-geuthur-react 2.0.1, the language files are revalidated on every page load, so new translations show up without a hard reload

## [5.6.0] - 2026-12-20

### Added

- Overview: pulsing "Due" badge on the Account button when the own tax account has an open payment
- Overview: managers see the number of open invoices as a badge on the Payments button

### Changed

- German translation of the new overview badges (Weblate)

## [5.5.0] - 2026-12-19

### Added

- Finance report tab for corporations and alliances: monthly income, expenses and taxes, categories, wallet divisions and tax accounts, with the same card style as the dashboard statistics
- README: finance report in the feature list and screenshots

### Changed

- German translation of the finance report (Weblate)

## [5.4.1] - 2026-12-13

### Fixed

- Weblate project slug in `.make/config.ini` is `allianceauth` (was `alliance-auth`), so `Report-Msgid-Bugs-To` in the translation files points to the right Weblate page
- Corporation updates without a token with the required roles show a token error instead of `ValueError: No security requirement satisfied`

## [5.4.0] - 2026-12-09

### Added

- Account history per tax account: every tax deduction, credited or reversed payment and reset with the balance before and after
- Account history entry (without deduction) when a due tax is skipped because the account is tax-free or was deactivated manually
- Tests: `test_client_loads_with_debug_disabled` checks that the ESI client loads every operation the app needs with `DEBUG=False`
- Test: the English translation template must not contain `_plural` keys or a plain key next to its `_one`/`_other` forms (Weblate reports them as duplicate strings)

### Fixed

- Security (dev only): `i18next-scanner` uses the app's i18next through `overrides` instead of its bundled i18next 23 (GHSA-6jcc-5g8w-32mx); new plural keys get `_one`/`_other` instead of `_plural`; minimatch 11.0.10 (GHSA-3924-r96c-gp9w)
- Migrations depend on `eveonline.0019_v5squash` instead of `0017_…`, which Alliance Auth 6 no longer ships
- Account status badge in the payment details raised `TypeError` on Django 6 because `format_html()` was called without arguments; values are now passed as placeholders
- Permission test also checks `permissions_required`, `has_perms` and every entry of a permission list, so `taxsystem.create_access` in `add_corp` and `add_alliance` is checked too
- Log entries show the calling module again (e.g. `taxsystem.tasks`) instead of `taxsystem.providers` for every message: `AppLogger` names each entry after the module it comes from
- Status badges on the account cards had no color; Paid is green, Unpaid red, the account status green when active, amber otherwise
- Status badge in the account table colored inactive accounts green and ignored translated labels

### Changed

- `User` comes from Alliance Auth (`allianceauth.authentication.models`) instead of Django; migration `0020_usersettings_user_aa_proxy` points `UserSettings.user` to it (no database change)
- Requires Alliance Auth 5.5 or newer
- README: new layout with feature table, screenshot grid, step-by-step installation, permission and settings tables with current defaults and an update guide; translation details for developers moved to CONTRIBUTING.md
- User manual: matches the current app (adding alliances, deleting payments, filter sets, account status, tax deduction, notifications, no data export)
- Account balance is green when positive, red when negative and neutral at zero (account overview, tax accounts, account history)
- Frontend: aa-geuthur-react 2.0.0
- CI: checks run only on pull requests and pushes to `master`; the separate PyPI build test workflow is removed, `release.yml` builds the package on release
- CI: Python tests run on 3.12 to 3.14 (3.10 and 3.11 dropped) and also against MySQL 9.7
- Requires Python 3.12 or newer
- pre-commit targets Python 3.12 (pyupgrade, black, blacken-docs, pylint), `tox.ini` no longer lists Python 3.11
- Tests: new tox environment `allianceauth-development` (`make tox-tests-development`) and non-blocking CI job "AA Development" test against Alliance Auth 6 / Django 6
- CI: non-blocking job "AA Migration" upgrades a MariaDB database from Alliance Auth 5 to Alliance Auth 6 and checks that the data is kept (`.github/scripts/aa6-migration-check.sh`, app-specific `aa6_migration_check.py`)

### Removed

- Unused `enabled` state of filter sets and its `switch-filter` API endpoint

## [5.3.0] - 2026-11-24

> [!WARNING]
>
> Basic access is only granted by `basic_access`. Users with higher permissions (`create_access`, `manage_*`, `admin_access`) but without `basic_access` lose access to the API and to the pages to add a corporation or alliance. Grant `basic_access` to these users or groups.

### Fixed

- [FIX] React Query no longer retries 403, 404 and other 4xx answers three times, so the error shows at once instead of after about seven seconds (`createQueryClient` of `aa-geuthur-react` 1.7.0).
- [FIX] The menu badge no longer counts members of a tax-free group as unpaid.
- [FIX] Accounts of tax-free group members are shown as "Tax-Free" instead of unpaid (account overview, account list of the owner) and no longer count as unpaid in the owner statistics.
- [FIX] New, returning or newly activated members start with their free first period right away and are no longer shown as unpaid (menu badge, account overview, payment reminder) until the daily deadlines run.
- [FIX] The Discord webhook URL (with its token) is no longer logged or raised when a webhook notification fails.
- [FIX] A Discord webhook message that `dhooks_lite` rejects (e.g. content over 2000 characters) no longer fails the task and is not retried; only the type of the error is logged. Network errors are still retried.
- [FIX] Alliance accounts now count for the menu badge (own unpaid account, open invoices for alliance managers) and only notified alliance accounts get a reminder timestamp.
- [FIX] The account list of an owner no longer runs two extra database queries per account.
- [FIX] The payments and members update tasks no longer run an extra database query per account to read its characters.
- [FIX] Deleting an unknown member or adding a custom payment to an unknown account now answers 404 instead of a server error (500).
- [FIX] Security alerts for `minimatch` and `zod` in the dev dependencies (eslint 10.15, typescript-eslint 8.73, zod 4.6.7).

### Changed

- [CHANGE] The image helpers moved from `helpers/lazy.py` to `helpers/eveonline.py` (template state), and the admin logos use the public Alliance Auth image functions; display unchanged.
- [CHANGE] The update status of an owner is computed by the manager of its status model through `UpdateManagerMixin.get_status` (as in the template); an owner with token errors in several sections now shows "Token Error" instead of "Error".
- [CHANGE] Every URL of the API requires `basic_access` (403 otherwise), and `add_corp` and `add_alliance` require it in addition to `create_access`.
- [CHANGE] The Discord notification module moved to `taxsystem/thirdparty/discord.py` and matches the template building block (incl. webhook delivery); notifications behave as before.
- [CHANGE] i18next 27, react-i18next 18 (`aa-geuthur-react` `^1.8.0`) and stylelint 18 (pre-commit hook with `--config-basedir`). A plural form left empty in a language (e.g. `_few` in pl, ru, uk) now shows that language's `_other` form instead of English.
- [CHANGE] The stylelint pre-commit hook now checks the source CSS in `frontend/src/` (built bundles stay excluded); its findings are fixed without visual change (hex colors as equivalent `rgb()`)
- [CHANGE] Frontend uses `aa-geuthur-react` 1.5.0: owner cards, `OwnerPortrait`, design tokens, the i18next setup and the user settings hook come from the package instead of copies in the app. On the settings page the alliance badge is green, a section with a token error has a red dot and the glow of owners with an error is animated.
- [CHANGE] Every error response of the API (4xx and 5xx) has the body `{"error": "<text>"}` (`ErrorSchema`) and every endpoint lists its 403 in the OpenAPI schema; the bodies of the formerly `{"success": false, "message": ...}` and `{"detail": ...}` errors change, status codes and success responses stay. The interface shows the reason of the API instead of a fixed text.
- [CHANGE] API endpoint `admin/tasks/run/` moved to `administration/tasks/run/`; the owner management endpoints moved from `api/admin.py` to `api/manage.py` (tag "Manage", paths unchanged).
- Internal: The owner access helper of the API follows the template (`get_object_with_access` returns `(allowed, object)`, `get_owner(..., manage=True)` replaces `get_manage_owner`); responses stay the same.
- Internal: The frontend API calls are split by area into `Api/calls/<area>.ts`, each with its own query keys, replacing `Api/ApiCalls.ts` and `Api/query.ts`.
- Internal: ESLint enforces the import order React, third party, `@/`, styles (CSS imports via `@/` now belong to the `// Styles` group, as in the template).
- [CHANGE] Node 26 in CI and pre-commit, npm packages updated (minor and patch, `jsdom` 31, `@testing-library/jest-dom` 8); `stylelint`, `TypeScript`, `i18next` and `react-i18next` stay on their major version.

### Removed

- [REMOVED] Unused manager method `_move_tax_account_to_owner` (corporation and alliance).
- [REMOVED] Legacy API endpoints `manage/update-tax/`, `manage/update-period/` (use `manage/settings/`) and `approve-payment/`, `reject-payment/`, `undo-payment/`, `delete-payment/` (use `manage/action/`), plus unused frontend API calls.
- [REMOVED] Unused German keys from the English translation file.

## [5.2.0] - 2026-11-13

### Added

- [ADD] Shared frontend components `OwnerPortrait` and `SearchInput` and frontend hooks per area.

### Fixed

- [FIX] Members of a tax-free group no longer get the outstanding payment notification.
- [FIX] The per-owner task lock never worked (missing `QueueOnce` base), so the same owner could be queued several times.
- [FIX] Manual updates and the admin action "Force update" reported success even when the update was skipped as already queued or running.
- [FIX] Corporation ESI tasks now retry on ESI outages and limits instead of only setting an error status.
- [FIX] Restored the real Weblate frontend translations and added `cs` and `sk`.
- [FIX] Headers and filter button groups overflowing on small screens.
- [FIX] Pulsing menu and tab badges changed their size; only the glow pulses now.
- [FIX] Tests use their own Redis cache prefix and skip the daily ESI downtime check; `make coverage` returns the test status.

### Changed

- [CHANGE] The frontend uses the npm package `aa-geuthur-react` (1.4.0) for tables, modals, loaders, menus, filters and layout, including its bundled translations.
- [CHANGE] Tables migrated to TanStack Table v9.
- [CHANGE] Row actions in Administration and Owner Management are icon buttons in a `ButtonGroup` with tooltips.
- [CHANGE] The Settings menu badge shows the number of owners that are not up to date and is loaded with the menu.
- [CHANGE] The `user/` endpoint returns the `UserData` contract of `aa-geuthur-react` (`is_admin` is the superuser flag; `is_superuser`, `can_manage` and `can_create` removed).
- [CHANGE] Permissions are plain Django permissions in `General.Meta`, combined rules live in `GeneralManager` (`General.objects`); `General.Permission`, `get_perm`, `has_perm` and `has_any_perm` removed.
- [CHANGE] Language files hold only real translations; missing keys fall back to English.
- [CHANGE] Layout CSS replaced by Bootstrap utilities; buttons use Bootstrap 5 variants.
- [CHANGE] Logger, `UpdateManager` module, test base class, test factories (`aa-evesde-factory`) and GitHub workflows follow the `aa-example` template.

### Removed

- [REMOVED] Frontend copies now provided by `aa-geuthur-react`, unused CSS and `BaseModalQuery`.
- [REMOVED] Unused `update_status` fields `icon`, `code`, `color` and `html` in the owner dashboard API and the `UpdateStatus` HTML helpers.
- [REMOVED] Active/Deactivated badge on the owner cards of the Overview page.
- [REMOVED] Outdated `IMPROVEMENT_PLAN.md`.

## [5.1.0] - 2026-10-25

### Added

- [ADD] Red issue count badge on the `Settings` navigation item in `BaseMenu` that pulses (`aa-menu-badge-pulse`) whenever manageable corporations or alliances have active sync/token errors.

- [ADD] Settings owners endpoint `GET /taxsystem/api/settings/owners/` and update-all endpoint `POST /taxsystem/api/settings/owners/update-all/` with `force_refresh=false`.

- [ADD] Owners Update Status & Management section on `SettingsPage` with individual owner cards, status badges, sync times, section details, "Update All" button, and single owner "Update" button (each with `force_refresh=false` and 60-second cooldown timer).

- [ADD] Owner deletion modal with `BaseModal` on `SettingsPage`.

- **Administration View Unification**: Standardized the 4 top KPI metric cards (`bg-body border-secondary h-100 shadow-sm`) with dynamic "Sync Issues" indicator (Green Shield when 0 issues, Red AlertTriangle with counter badge when issues exist).

- **Collapsible Global Task Administration**: Converted the Global Task Administration panel into a collapsible accordion card with toggle button (`data-testid="toggle-task-panel"`), "Force Refresh ESI" toggle switch, and responsive nested task cards.

- **Filter Button Group**: Added standardized ButtonGroup for filtering owner types (`All`, `Corporations`, `Alliances`, `Sync Issues`) alongside the search input.

- **Pulsing Error Indicator**: Added `has_errors` detection to `OwnerOverviewSchema` in `overview.py` and rendered pulsing warning indicator (`aa-btn-warning aa-btn-pulse` with `aa-pending-dot-container`) on the `Manage` button for owners with active sync errors.

- [ADD] Permission codenames are defined in `General.Meta.permissions` in `taxsystem/models/general.py` (migration `0016_alter_general_options` only updates the model options).

- [ADD] `is_superuser` flag in the `/user/` endpoint so the frontend can show superuser-only controls.

- [ADD] Overall permission `taxsystem.admin_access` ("Has access to the whole Administration.") in `General.Meta.permissions`; it unlocks the Administration for all corporations and all alliances. The existing permission codenames are unchanged (migration `0017_alter_general_options` only updates the model options).

### Fixed

- [FIX] Added the translation keys `Select All` and `Force Refresh (Bypass Cache)` to the i18n files after the capitalization fix.
- [FIX] Unified the capitalization of UI strings: "Select All", "Force Refresh (Bypass Cache)", "Last sync", "Corporation not found" and "Filter set not found.".
- [FIX] Removed plain translation keys that duplicated their plural forms (`_one`/`_other`) in the English and German translation files, which caused Weblate "duplicate string in file" warnings.
- [FIX] Fixed Update Status card displaying green "Synchronized" badge when ESI sync errors occurred; now dynamically shows red `Sync Error` or warning `Token Error` with pinging animation and section breakdown.
- [FIX] Fixed the `import-headings` ESLint rule duplicating comments above the first import on every `--fix` pass, which could grow a file exponentially; added a unit test (`eslint-rules/import-headings.test.mjs`).

### Changed

- [CHANGE] Use the typographic ellipsis (`…`) instead of three dots in loading texts and placeholders; the translation keys changed accordingly.

- [CHANGE] Moved owner update and delete actions from `OwnerManagePage` header to `SettingsPage`.

- [CHANGE] Refactored `SettingsPage` to use modular `BaseOwnerSettingsSection` and `BaseOwnerCard` for unified owner settings management.

- [CHANGE] All permission checks (views, menu hook, API, managers) check permissions with Django and the full permission string.

- [CHANGE] Renamed "Superuser" to "Administration": API paths `superuser/owners/...` are now `administration/owners/...`, page route `/administration/` (`/superuser/` redirects), schemas, query keys and translations were renamed accordingly.

- [CHANGE] Administration access logic: `admin_access` is the overall permission (all corporations and alliances), `manage_corps` / `manage_alliances` unlock the Administration with all corporations / all alliances, `manage_own_corp` / `manage_own_alliance` with only the own corporation / alliance (of the main character); permissions combine (union). The menu entry, the `is_admin` flag and all `administration/owners/...` endpoints use these permissions (403 for owners the user may not administer; the list only contains permitted owners); superusers keep access implicitly. NPC corporations (ID below 10,000,000) are never listed and return 404 on the detail endpoints.

- [CHANGE] Only superusers may trigger global update tasks (`admin/tasks/run`) and use `force_refresh`; managers sending `force_refresh=true` to the owner update endpoints receive 403. The Global Task panel and the force refresh option are only shown to superusers.

- [CHANGE] Frontend structure aligned with aa-ledger: flat `Pages/`, page-specific tabs and modals moved to `Components/OwnerManage/`, entry files renamed (`Main.tsx`, `Routing.tsx`, `constants.ts`, `Styles/index.css`); unused `Pages/Admin/AdminPage.tsx` removed.

- [CHANGE] Administration owners table: the status badge is now clickable when an owner has an error message or a token error and opens a new `AdministrationErrorModal` with the full message (default text for token errors without message) instead of showing the message inline; removed the unused `.errorMessage` CSS class.

- [CHANGE] Consolidated the frontend formatting helpers in `Utils/format.ts` (`formatNumber`, `formatCompactNumber`, `formatIsk`, `formatDate`, `formatRelativeTime`, `formatEta`) with a single `en` locale fallback; `renderTooltip` now lives only in `Utils/bootsTrap.tsx` and `renderHtml` in `Utils/general.tsx`. ISK amounts that were followed by a literal `ISK` no longer show the unit twice.

- [CHANGE] Replaced `BaseTable` with the shared implementation from `aa-ledger` (new toolbar, `variant` is now `default` or `light`, table styles moved to `Styles/table.css`); row selection is kept. Owner type badges in the settings use the `aa-ledger` colors (`primary` / `info`).

- [CHANGE] Replaced `pook` with `pookx` in the test dependencies and removed the custom `httpx2` pook interceptor, which `pookx` now provides.

### Removed

- [REMOVED] Redundant `is_superuser` branches in the owner and payment managers (superusers pass `has_perm` anyway).

## [5.0.7] - 2026-10-19

### Added

- **Superuser Administration**: Standardized Superuser management page (`/superuser/`) and backend endpoints (`superuser/owners/`, `superuser/owners/{owner_type}/{owner_id}/update/`, `superuser/owners/{owner_type}/{owner_id}/`, `superuser/owners/{owner_type}/{owner_id}/inspect/`).
- **Superuser Navbar Navigation**: Added distinct red Superuser navigation item (`.aa-nav-danger`) with `ShieldAlert` icon visible exclusively to superusers.
- **Deep-linking & Inspection Support with `nuqs`**: Enabled URL-driven owner inspection (`?inspect=<id>&type=<corporation|alliance>`) with seamless browser Back/Forward navigation.
- **Owner Action Dropdown**: Added individual owner action menus for manual update, force refresh, deep inspection, and safe deletion with confirmation modal.

### Fixed

- Switchting Account to Inactive instead of Deactivated
- Deactivated User was not path of is_tax_free

### Changed

- **Terminology Standardization**: Renamed "Superadmin" menu item and administrative references to "Superuser" across navigation and API schema.

## [5.0.6] - 2026-10-18

### Changed

- **Alliance Auth Flatly & Darkly Theme Compatibility**: Updated CSS design tokens and theme-specific overrides (`html[data-theme="flatly"]`, `html[data-theme="darkly"]`) in `index.css` and `SettingsPage.module.css` for full theme compatibility with light and dark themes. Modernized inputs, dropdowns, table shells, and status indicators.
- **Card-Based UI Architecture**: Replaced all `<main>` and `<section>` HTML elements across headers, overview, admin, member accounts, owner management, settings, payments, my payments, and 404 pages with `react-bootstrap` `Card`, `Card.Body`, and `Card.Header` components.

## [5.0.5] - 2026-10-17

### Fixed

- **Alliance Groups in Groups API**: Removed corporation owner restriction for group creation in the groups API, enabling alliance owners to create and manage tax-free groups.

## [5.0.4] - 2026-10-11

### Fixed

- **Missing Migration**: Fixed issue where users updating from 4.x to 5.x were missing the required database migration for `alliance_group`.

## [5.0.3] - 2026-10-11

### Added

- **Needs Approval Option**: Added "Needs Approval" option to payments filter.

## [5.0.2] - 2026-10-11

### Fixed

- **Unintended token error**: Resolved an issue where HTTP 404 errors were incorrectly flagged as token errors, causing unnecessary "token_error" status flags.

## [5.0.1] - 2026-10-11

### Added

- Autonomous UpdateManager: Added `get_sections_to_update` and `execute_section` to encapsulate the complete section lifecycle.
- Bulk payment actions in Payments Management (multi-select rows to bulk approve, reject, undo, or delete payments)
- Dedicated backend API endpoint for bulk payment actions (`/taxsystem/api/owner/{owner_id}/manage/payments/bulk-action/`)

### Fixed

- **Unintended token error**: Resolved an issue where HTTP 404 errors were incorrectly flagged as token errors, causing unnecessary "token_error" status flags.

### Changed

- Relocated `CorporationUpdateSection`, `AllianceUpdateSection`, `UpdateSection`, and `UpdateStatus` from `taxsystem.models.helpers.textchoices` to `taxsystem.models.helpers.update_manager` and updated all related imports.
- Modularized `UpdateManager` with standardized `owner` queries, removing dynamic reflection methods (`_get_owner_field_name`, `_owner_filter`).
- **Direct Task Execution**: Executed corporation and alliance update sections sequentially and directly in-process instead of subtask chaining.
- **Graceful ESI 304 & 5xx Handling**: Handled HTTP 304 Not Modified without raising errors and gracefully caught ESI 5xx/RequestError without flagging false token errors.
- **Freshness Evaluation**: Evaluated `need_update` based on `last_run_finished_at` to prevent repeated polling when ESI responses are not modified.

### Removed

- Removed `UpdateSection`, `CorporationUpdateSection`, `AllianceUpdateSection`, and `UpdateStatus` from `taxsystem.models.helpers.textchoices`.

## [5.0.0] - 2026-10-08

### Added

- Modern React user interface
- Member account overview with personal balances and tax statuses
- Multi-account support with separate accounts per corporation and alliance
- Automatic tax exemption for missing members and accounts where the main character belongs to another entity
- Pending payment indicators with quick actions to approve, reject, or undo payments
- Quick payment status filters (All, Paid, Unpaid) in the tax accounts table
- Alt character modal in members table grouped by main character
- Complete German localization
- Unified payment action API endpoint (`manage_payment_action`) supporting approve, reject, undo, and delete actions
- Unified payments query API endpoint supporting `scope` and `character_id` parameter filtering
- Unified owner settings API endpoint (`update_owner_settings`) for tax amount and period configuration
- Centralized TanStack Table column definitions (`src/Components/Tables/`) for accounts, members, alts, groups, filters, history, and payments
- Reusable `ButtonGroupFilter` component for consistent filter button styling across accounts, payments, and overview
- Reusable `PaymentActionButtons` and `PaymentActionModals` components with shared `usePaymentActions` hook

### Fixed

- Payment status filtering in localized languages
- Action buttons in payment and member management modals

### Changed

- Automatic reactivation of tax accounts when switching main character
- Standardized ISK formatting and improved history status badges
- Consolidated duplicate payment action and query implementations in backend while preserving backward-compatible route wrappers
- Consolidated and streamlined frontend components, reducing duplication across payments and management views

### Removed

- Unused bulk action endpoints for tax accounts and payments
- Redundant payments history route in logs API
- Legacy jQuery/DataTables scripts, styles, and server-rendered action buttons
- Unused template boilerplate components and dead code (security badges, asteroid mining ore columns, live query pings)

## [4.0.2] - 2026-09-06

### Added

- Tax Free Group Managment - You can access the Admin History View through `Manage Tax System`
- `Pook` package that provides a more efficient approach to handling ESI calls at the http level.
- Admin History - You can access the Admin History View through `Manage Tax System`
- ActionType for History Logs

### Fixed

- related name issues in Alliance/Corporation Admin Logs
- Wrong State in Switch Account

### Changed

- Modernized Test Enviroment

### Removed

- ESI Test Stub
- DataTable v2 (use AAv5 DT2)

## [4.0.1] - 2026-07-14

### Changed

- `DownTimeError` Will no longer send out warning logs
- pin `allianceauth` to `>=5.2`
- Update Authentication Foreign from AA v5.2

## [4.0.0] - 2026-05-09

> [!IMPORTANT]
>
> This Release needs at least Alliance Auth v5
> Please make sure to update your Alliance Auth before you install this APP

### Added

- Compatibility to Alliance Auth v5

### Removed

- Compatibility to Alliance Auth v4

## [3.0.4] - 2026-05-03

### Added

- Discord Notification System, Automated alerts for outstanding payments at both the Alliance and Corporation levels.
- `tax_message` field for Owner to specify custom First Message.

Configuration
The frequency of these alerts can be managed through the following setting:

```shell
TAXSYSTEM_NOTIFICATION_EXPIRATION_DAYS = "1"
```

Defines the timeframe (in days) before a notification expires. The system will only trigger a new Discord alert for the outstanding balance once this period has elapsed. This prevents notification fatigue while ensuring consistent follow-up on unpaid dues.

### Changed

- Enhance error handling for ESI downtime and update retry logic in providers
- Update Translation

## [3.0.3] - 2026-04-14

> [!WARNING]
>
> If you are not having already follow all instructions for v2.0.2 you need to do that now, otherwise this version will not work!

You can install the previous version with

```shell
pip install aa-taxsystem==2.0.2
```

### Added

- Python 3.13 Support

### Changed

- Allow Negative Numbers in adjustment payments

## [3.0.2] - 2026-03-30

> [!WARNING]
>
> If you are not having already follow all instructions for v2.0.2 you need to do that now, otherwise this version will not work!

You can install the previous version with

```shell
pip install aa-taxsystem==2.0.2
```

Follow the [Instructions](https://github.com/Geuthur/aa-taxsystem/blob/master/CHANGELOG.md#202---2026-02-26) and then upgrade to v3

### Fixed

- Update corporation and alliance update tasks to use eve_id for processing (#185)
- Update task arguments to use owner_eve_id for corporation and alliance updates
- Update force_update method to use owner_eve_id for corporation owner
- Update corporation and alliance update tasks to use eve_id for processing

## [3.0.1] - 2026-03-30

> [!WARNING]
>
> If you are not having already follow all instructions for v2.0.2 you need to do that now, otherwise this version will not work!

You can install the previous version with

```shell
pip install aa-taxsystem==2.0.2
```

Follow the [Instructions](https://github.com/Geuthur/aa-taxsystem/blob/master/CHANGELOG.md#202---2026-02-26) and then upgrade to v3

### Added

- Test Preperation for AAv5 Release

### Fixed

- Add null check for first party in journal
- Task Tests

### Changed

- refactor task parameters and add retry manager for corporation and alliance updates

## Description

## [3.0.0] - 2026-03-17

> [!WARNING]
>
> If you are not having already follow all instructions for v2.0.2 you need to do that now, otherwise this version will not work!

You can install the previous version with

```shell
pip install aa-taxsystem==2.0.2
```

Follow the [Instructions](https://github.com/Geuthur/aa-taxsystem/blob/master/CHANGELOG.md#202---2026-02-26) and then upgrade to v3

### Removed

- `django-eveuniverse` dependency

## [2.0.2] - [2.0.2.1] - 2026-02-26

### Changed

- Operational code has been refactored and the dependency `django-eveuniverse` will be removed with the v3.
- Enhance bulk_resolve_names to handle existing IDs and new entity creation ([#172](https://github.com/Geuthur/aa-taxsystem/issues/172))

> [!IMPORTANT]
>
> Please note that this release involves structural dependency changes.
> To avoid any service disruptions, it is essential to read the update manual prior to performing the upgrade.

```shell
python manage.py migrate
python manage.py taxsystem_migrate_eveentity
```

## [2.0.1] - 2026-02-10

### Changed

- Updated Translation
- Simplified German Translation for Requests

### Fixed

- Improved naming consistency in hints and modal text
- ESI Retry Manager for `HTTPServer` Errors
- Missing Migration
- Handle RequestError in `retry_task_on_esi_error`

### Removed

- HTTPServer Catch in `update_section_if_changed`

## [2.0.0] - 2025-12-31

> [!WARNING]
> We changed the Payments Information, please use the following django command to migrate old Payments
> You need to execute the following commands in order to avoid issues

```bash
python manage.py taxsystem_cleanup_payments
python manage.py taxsystem_migrate_payments
python manage.py migrate
```

> [!NOTE]
> `entry_id` entry_id from Corporation/Alliance Payments Model is deprecated and will be deleted with version 2.1, a Migration is necessary to avoid data loss!

### Added

- Implement Bulk Actions for payments management, including modals and checkbox selection
- Implement UpdateManager Class for Tasks
- Implement Bulk Actions in Managment View
- Implement AppLogger and retry_task_on_esi_error for enhanced logging and error handling
- Implement Icon Backend Creation
- Implement Alliance Tax System
- Implement Filter Match Type
- Test Enviroment with NoSocket Function and OpenAPI ESI Stub Class for ESI Tests
- Added DataTable v2 [Version 2.3.5](https://cdn.datatables.net/2.3.5/)
  - `ColumnControl` Extensions [Docs](https://datatables.net/extensions/columncontrol/)
  - `FixedHeader` Extensions [Docs](https://datatables.net/extensions/fixedheader/)
  - Translation for DataTable
- API
  - Payments API Endpoint
  - Logs API Endpoint
  - Filter API Endpoint
  - Corporation API Endpoint
- Enhance payment modals with reset functionality and reload logic
- Django Backend Administration
  - `AllianceOwnerAdmin` class with:
    - List display showing alliance info, corporation link, and last update timestamp
    - Force update action for manual data refresh
    - Read-only permissions (no add/change capabilities)
    - Optimized queryset with `select_related` for corporation data
  - `CorporationOwnerAdmin` enhanced with:
    - Force update action for manual data refresh
    - Last update timestamp display with humanized time
- Documentation
  - Comprehensive User Manual (`docs/USER_MANUAL.md`)
    - Getting Started Guide
    - Adding Corporations and Alliances
    - Payment System explanation (automatic vs manual approval)
    - Filter System tutorial with examples
    - Account Management guide
    - Administration features
    - FAQ and troubleshooting
  - README.md updated with:
    - New permissions documentation (Alliance permissions)
    - Documentation section with link to User Manual
    - Updated features list (Multi-Owner Support, Alliance Tax System)
- and many more...

### Fixed

- Balance named as Balance Due
- AttributeError: 'NoneType' object has no attribute 'character_id' in Payments Situations
- CSS Issues with Standard AA Theme
- missing get_visible for Alliance Payments

### Changed

-
- Reset `deposit` and Update Status in Task `update_corp_tax_accounts`, `update_ally_tax_accounts`
- Payments with Status `pending` or `needs_approval` highlighted in yellow
- Use AA `numberFomatter` for Currency in JavaScript
- Refactored Doc Strings for greater clarity
- Payments are now only displayed depending on the user's permission.
- Moved Manage Post Requests from Views to API
- Refactored JS Structure
  - Optimized Modal System
  - Optimized DataTable Structure
  - Unified Modal Structure
  - Unified Settings Structure
  - Unified DataTable Structure
- Optimized Settings System
  - Added Locale
  - Added DataTable Settings
- Refactored Template Structure
- All views are now accessible with or without specifying corporation_id/alliance_id. If not provided, the user's main character's corporation/alliance is used by default.
- Renamed `Manage Tax System` to `Manage Corporation` or `Manage Alliance`
- Index page (`/`) now redirects to Owner Overview instead of payment list
- Task Queue Order

### Removed

- CSS Arrows for Editable Popup
- `taxsystem_static` templatetag
- `allianceauth-app-utils` dependency
- unused ESI-related functions and imports from decorators.py
- unused EVE Online and Fuzzwork API settings from app_settings
- unused add_info_to_context function
- unused custom exception classes from errors.py

## [2.0.0-beta.6] - 2025-12-22

### Fixed

- missing get_visible for Alliance Payments

## [2.0.0-beta.5] - 2025-12-22

### Fixed

- AttributeError: 'NoneType' object has no attribute 'character_id' in Payments Situations

### Added

- Beta Migration Command for Beta Tester (will be deleted with Release v2.0.0)

## [2.0.0-beta.4] - 2025-12-21

> [!WARNING]
> We changed the Payments Information, please use the following django command to migrate old Payments
> You need to execute the following commands in order to avoid issues with later versions

```bash
python manage.py taxsystem_cleanup_payments
python manage.py taxsystem_migrate_payments
python manage.py migrate
```

> [!NOTE]
> `entry_id` entry_id from Corporation/Alliance Payments Model is deprecated and will be deleted with version 2.1, a Migration is necessary to avoid data loss!

### Added

- UpdateManager Class for Tasks
- Bulk Actions in Managment View
- Translation for DataTable
- implement AppLogger and retry_task_on_esi_error for enhanced logging and error handling
- OpenAPI ESIStub Class
- Detailed Doc Strings
- API
  - Payments API Endpoint
  - Logs API Endpoint
  - Filter API Endpoint

### Changed

- removed Arrows for Editable Popup
- Payments are now only displayed depending on the user's permission.
- Moved Manage Requests to API
- Refactored API Structure
  - Icons Helper Function
- Added DataTable v2 [Version 2.3.5](https://cdn.datatables.net/2.3.5/)
  - `ColumnControl` Extensions [Docs](https://datatables.net/extensions/columncontrol/)
  - `FixedHeader` Extensions [Docs](https://datatables.net/extensions/fixedheader/)
- Refactored JS Structure
  - Optimized Modal System
  - Optimized DataTable Structure
  - Unified Modal Structure
  - Unified Settings Structure
  - Unified DataTable Structure
- Optimized Settings System
  - Added Locale
  - Added DataTable Settings
- Refactored Template Structure
- use AA `numberFomatter` for Currency

### Fixed

- CSS Issues with Standard AA Theme

### Removed

- `taxsystem_static` templatetag
- `allianceauth-app-utils` dependency
- unused ESI-related functions and imports from decorators.py
- unused EVE Online and Fuzzwork API settings from app_settings
- unused add_info_to_context function
- unused custom exception classes from errors.py

## [2.0.0-beta.3] - 2025-12-03

> [!WARNING]
> We changed the Payments Information, please use the following django command to migrate old Payments
> You need to execute the following commands in order to avoid issues

```bash
python manage.py taxsystem_cleanup_payments
python manage.py taxsystem_migrate_payments
python manage.py migrate
```

### Changed

- entry_id is now nullable and unique to prevent multiple entries from ESI Fetch

### Added

- TAXSYSTEM_BULK_BATCH_SIZE: Configurable batch size for `bulk_create`, `bulk_update` — prevents `max_allowed_packet` errors by splitting large inserts

## [2.0.0-beta.2] - 2025-12-02

### Fixed

- Row colors not work
- Improve payment count logic to accurately reflect active payments
- Update main character status to active when relevant
- Corporation Payments have no Owner ID

### Changed

- Add character_id parameter to account view for enhanced functionality
- Fix parentheses placement in payment account tax period check for clarity
- Refactor payment account management to improve account checking and reactivation logic

## [2.0.0-beta.1] - 2025-11-24

> [!WARNING]
> We changed the Payments Information, please use the following django command to migrate old Payments

```bash
python manage.py taxsystem_migrate_payments
```

### Added

- Implement payment system add payments button and associated template
- Enhance payment modals with reset functionality and reload logic
- Reset deposit and update status for payment accounts on owner change
- shared constant `AUTH_SELECT_RELATED_MAIN_CHARACTER` in `taxsystem/constants.py` to centralize repeated `select_related` fields
- `check_tax_accounts` method to manage payment account statuses
- Django Admin Integration
  - `AllianceOwnerAdmin` class with:
    - List display showing alliance info, corporation link, and last update timestamp
    - Force update action for manual data refresh
    - Read-only permissions (no add/change capabilities)
    - Optimized queryset with `select_related` for corporation data
  - `CorporationOwnerAdmin` enhanced with:
    - Force update action for manual data refresh
    - Last update timestamp display with humanized time
  - Comprehensive admin test suite (`taxsystem/tests/test_admin.py`)
    - 19 test methods covering both admin classes
    - Tests for list display, entity pictures, permissions, force update actions
    - Queryset optimization validation
- Documentation
  - Comprehensive User Manual (`docs/USER_MANUAL.md`)
    - Getting Started Guide
    - Adding Corporations and Alliances
    - Payment System explanation (automatic vs manual approval)
    - Filter System tutorial with examples
    - Account Management guide
    - Administration features
    - FAQ and troubleshooting
  - README.md updated with:
    - New permissions documentation (Alliance permissions)
    - Documentation section with link to User Manual
    - Updated features list (Multi-Owner Support, Alliance Tax System)

### Changed

- Update type annotations for manager objects in Corporation models
- Refactor activity calculation to return numeric values and update related templates for consistent display
- Refactor payment account management and update member tracking logic
- Model Protection
  - `AllianceOwner.corporation` ForeignKey changed from `CASCADE` to `PROTECT`
  - Prevents accidental deletion of CorporationOwner when referenced by Alliance
  - Must explicitly delete AllianceOwner before deleting linked Corporation
- Enhance card body styling for Own Payments and Payments pages

## [2.0.0a3] - 2025-11-22

### Added

- `next_due` property to PaymentAccount and update related views and templates

### Changed

- Generic Views Refactoring
  - `account()` view now supports both Corporation and Alliance owners
  - `faq()` view now supports both Corporation and Alliance owners
  - Views use `get_manage_owner()` for unified owner retrieval
  - Dynamic owner type detection with isinstance() checks
  - Generic Status checks instead of hardcoded CorporationPaymentAccount
  - Backwards compatible context keys maintained
- Humanized Date Display
  - `last_paid` and `next_due` in manage.js now use `moment.fromNow()` for relative time display
  - Account template now uses Django's `naturaltime` filter for all date fields
  - More intuitive date representation (e.g., "2 days ago", "in 5 days")
- View Permission Fix
  - `generic_owner_own_payments()` now correctly uses `get_corporation()` and `get_alliance()` instead of management methods
  - End-user view no longer requires management permissions

## [2.0.0a2] - 2025-11-22

### Fixed

- MultipleObjectsReturned: get() returned more than one AlliancePayments -- it returned 2!

## [2.0.0a1] - 2025-11-22

### Added

- Alliance Tax System
  - Payments
  - Payment Accounts
- Owner Overview Page (`/owners/`)
  - Unified view displaying both Corporations and Alliances
  - Permission-based action buttons (Payments/Manage)
  - DataTables integration with responsive design
  - Portrait display for all owners
  - Active/Inactive status badges
  - Dark theme compatible (btn-warning for manage buttons)
  - Automatic redirect from index to owner overview
- Administration view now checking for permission and if Corporation is still available
- EVE Portrait and Logo Helper Functions
  - Backend lazy helpers: `get_character_portrait_url()`, `get_corporation_logo_url()`, `get_alliance_logo_url()`
  - Template tags: `|character_portrait_url:size`, `|corporation_logo_url:size`, `|alliance_logo_url:size`
- Owner Permissions via Manager Methods
  - `CorporationOwner.objects.manage_to(user)` and `AllianceOwner.objects.manage_to(user)`
  - `visible_to(user)` methods for broader visibility
- Menu navigation now points to Owner Overview instead of payment list

### Fixed

- Test Suite after API parameter migration (158 tests passing, 71% coverage)
  - Updated test parameters from `corporation_id` to `owner_id` for generic owner endpoints
  - Fixed payment creation in character tests to use correct `owner_id` field
  - Fixed response assertions to match new "owner" schema
  - Added missing `MessageMiddleware` to test requests
  - Created missing test data for manage_user tests
  - Fixed FAQ URL routing in access tests
  - Implemented Alliance payment tests with proper factory functions
  - Performance tests now use `assertIsNotNone()` instead of silent skipping
- DataTables warning for empty Owner Overview table (incorrect column count)
- Owner Overview now uses `visible_to()` instead of `manage_to()` for correct permission filtering

### Changed

- Refactor Tax System and prepare for Alliance Tax System migration
- All views are now accessible with or without specifying corporation_id/alliance_id. If not provided, the user's main character's corporation/alliance is used by default.
- Renamed `Manage Tax System` to `Manage Corporation` or `Manage Alliance`
- Index page (`/`) now redirects to Owner Overview instead of payment list
- Owner Overview removes `get_status` column (admin-focused, not user-focused)
- Empty state message changed from "manage" to "view" for better user understanding
- Task Queue Order
- Performance Optimization: N+1 Query Fixes
  - Payment queries now use `select_related()` for account, user, profile, and main_character (70-80% query reduction)
  - Payment System uses `prefetch_related()` for character_ownerships (85-90% query reduction)
  - Members queries optimized with `select_related()` for owner relationships (60-70% faster)
- API Migration: Generic owner endpoints now use `owner_id` parameter instead of `corporation_id`
  - Affects: filter management, payment system, and filter set endpoints
  - Corporation-specific endpoints still use `corporation_id`
- Views Terminology: Permission error messages for generic owner operations now use "owner" instead of "corporation"
- Database Indexes for Performance
- Test Quality: All tests must work properly or fail with clear assertions (no silent skipping allowed)
  - AlliancePayments: Composite index (account, owner_id, request_status, -date) + (request_status, -date)
  - CorporationPayments: Composite index (account, owner_id, request_status, -date) + (request_status, -date)
  - Members: Indexes on (owner, character_name) + (status)
  - Expected: 50%+ faster filtered queries, combined with N+1 fixes: 60-80% total improvement
- Statistics Query Optimization
  - Analyzed and confirmed all statistics functions already use optimal single aggregate() queries
  - `get_payments_statistics()`: 1 query for all counts (total, pending, automatic, manual)
  - `get_payment_system_statistics()`: 1 query for all counts (users, active, inactive, deactivated, paid, unpaid)
  - `get_members_statistics()`: 1 query for all counts (total, mains, alts, unregistered)
  - Dashboard statistics: 3 optimized queries (1 per table) vs potentially 10+ separate queries
  - Result: Already using best-practice aggregate() approach - no further optimization possible

## [1.0.2] - 2025-11-20

### Changed

- Dependencies
  - `django-eveuniverse` set to `1.6`
  - `django-ninja` set to `>=1.5,<2`
  - `allianceauth-app-utils` set to `>=1.3`
  - `django-esi` set to `>=8,<9`

### Removed

- `django-ninja` dependency pin `<1.5`
- csrf arg from `django-ninja`
- allow-direct-references

## [1.0.1] - 2025-11-13

### Added

- Temporary pin `django-ninja` to `django-ninja<=1.5`
  - https://github.com/vitalik/django-ninja/pull/1524

### Fixed

- Statistics is not showing when Data is `null`

### Changed

- Switch to OPENAPI3 ESI Client
  - Dependency `allianceauth-app-utils` set to `2b1`
  - Use new ETag System from `django-esi`
- Updated dependencies
- Updated README url for translations

## [1.0.0-beta.1] - 2025-11-03

> [!CAUTION]
>
> This is a BETA version, not intended for production use!
> Please test it in a test environment first and [report any issues].

### Changed

- Switch to OPENAPI3 ESI Client
- Updated dependencies
- Updated README url for translations

> [!WARNING]
> We changed the Payments Information, please use the following django command to migrate to new payments

```bash
python manage.py taxsystem_migrate_payments
```

## [0.7.2] - 21.10.2025

### Fixed

- Long loading issue in Payments View

## [0.7.1] - 21.10.2025

### Added

- Makefile System
- Custom Payments
- Contributing Guidelines

### Changed

- Open previous Modal if exist
- Updated Translations
- Updated Pre-Commit
- Updated npm
- moved `reloadStatistics` to bundle
- Updated ESI Status Check to fit new rate-limit guidelines

### Fixed

- CSS Issues
- Approve Modal not working in Admin View
- NoneType error in `division` property
- Payments should be Corporation related

## [0.7.0] - 22.08.2025

### Removed

- Smart Filter, Smart Group

### Added

- Filter System
  - Add Filter
  - Add Filter Set
  - Filter Modal
- Payments Manager Test

### Chaned

- Add Filter Menu to Administration

## [0.6.3] - 01.08.2025

### Changed

- Removed Payments, Payment System, Own Payments State Save
- Updated German Translation
- Table Sorting for Payments
- Renamed Last Paid to Last Debit
- Use Localisation in Administration Dashboard

## [0.6.2] - 26.07.2025

### Added

- Update Status Sections in Administration Dashboard

### Fixed

- Corporation Wallet Journal not Updating until ETag expire

### Changed

- Moved Update Status Icon to Update Status Dashboard
- `Wallet Activity` Exclude transactions within Corporation

## [0.6.1] - 22.07.2025

### Fixed

- NoneType Error in Administration Dashboard
- Missing Migration

### Removed

- 0006 Migration (created now by `calc_update_needed`)

## [0.6.0] - 11.07.2025

### Fixed

- Wallet Balance not updating correctly
- New Sections not included to Updates
- NoneType Error on Admin Dashboard

### Changed

- Use `Django SRI` for Cache Busting

### Added

- Account View
- FAQ View
- Not Paid Badge in Menu
- Wallet Activity (Last 30 Days)

## [0.5.9] - 11.07.2025

### Added

- dependabot
- `django-esi` dependency

### Changed

- Use `django-esi` new User Agent Guidelines

## [0.5.8] - 05.07.2025

### Changed

- Minimum dependencies
  - allianceauth>=4.8.0

### Fixed

- Missing Static images

## [0.5.7] - 2025-06-17

### Changed

- Divison 1 Name from "" to "Master Wallet"

### Added

- Divison to Payments View & Administration

### Fixed

- `has_paid` property

## [0.5.6] - 2025-05-28

### Added

- Update Section System - Inspired by @\[[Eric Kalkoken](https://gitlab.com/ErikKalkoken/)\]
  - TokenError Handler
  - HTTPInternalServerError, HTTPGatewayTimeoutError Handler
  - Update Section retrieves information between Etag System (Not Updating if NotModified)
  - Disable Update on Token Error
  - Update Information
  - Update Issues Badge
- Admin Menu (superuser only)
- Task System
  - Use Django Manager for Updates
  - Refactor Tasks
- Tests

### Changed

- Use app_utils `LoggerAddTag` Logger System
- Make `README` logger settings optional
- Changed model relation: `corporation` to `owner`
- Renamed payment_system functions args from `user_pk` to `payment_system_pk`
- Optimized url paths in settings
- Added related name for filters model
- Add mariadb 11.4 support
- Model relation from `corporation` to `owner`
- Add Permission req. for update tax views
- Add Python 3.13 support

### Fixed

- `add_corp` bool error

## [0.5.5] - 2025-04-02

### Added

- Timeout Handler for ESI Requests
- Check Payment Accounts
  - Check if Account is in Corporation
  - Update Account on Corporation Change
  - Reactivate Account on returning to Corporation
- `TAXSYSTEM_STALE_TIME` Defines the time (in days) after which data is considered outdated and needs a update
- Member Delete Button
  - Delete Missing Member from Corp Members list

### Changed

- Refactor Task Process
- Update Logger System

### Fixed

- Wrong Payment User Count on Corporation Leave
- Payments Error if no Main Character Exist

## [0.5.4.1] - 2025-02-17

### Hotfix

- Redirect Loop

## [0.5.4] - 2025-02-17

### Added

- Amount, Reason to Payment Details [#10](https://github.com/Geuthur/aa-taxsystem/issues/10)

### Changed

- Moved Templates
- Translations

## [0.5.3] - 2025-02-16

### Fixed

- Permission Issues

### Removed

- `manage_access` permission

## [0.5.2] - 2025-02-16

### Added

- Corporation Menu
- Own Payments View

### Changed

- CSS Style
- Cleaned templates

### Fixed

- Table Error Handler
- Wrong Permission in Administration View

## [0.5.1] - 2025-02-15

### Added

- API System
  - Administration
  - Account Payments Overview
  - Dashboard
  - Payments
  - Payment System
  - Payment Details
- Filter System with Hook Feature
  - Amount Filter
  - Reason Filter
  - Date Filter
- Corporation Overview
  - Members Tracking
  - Payment Users
- Payments
  - Automatic Payments Approves via Filter
  - Manual Approvment
- Models
  - OwnerAudit
  - Members
  - Payment System
  - Payments
  - WalletJournal
- Translation
  - German
  - English
- Tasks
  - Wallet Journal Task
  - Members Tracking Task
  - Payments Task
  - Payment System Task
  - Logs fo Payments
- Modal
  - Modal System
  - Approve Modal
  - Confirm Modal
  - Table Modal
- Logs
  - Log Payment Changes
  - Log Administration Changes

## [0.0.1] - 2025-02-06

### Added

- Initial public release

<!-- Links -->

[1.0.0-beta.1]: https://github.com/Geuthur/aa-taxsystem/compare/v0.7.2...v1.0.0-beta.1 "1.0.0-beta.1"
[1.0.1]: https://github.com/Geuthur/aa-taxsystem/compare/v0.7.2...v1.0.1 "1.0.1"
[1.0.2]: https://github.com/Geuthur/aa-taxsystem/compare/v1.0.1...v1.0.2 "1.0.2"
[2.0.0]: https://github.com/Geuthur/aa-taxsystem/compare/v1.0.2...v2.0.0 "2.0.0"
[2.0.0-beta.1]: https://github.com/Geuthur/aa-taxsystem/compare/v1.0.2...v2.0.0-beta.1 "2.0.0-beta.1"
[2.0.0-beta.2]: https://github.com/Geuthur/aa-taxsystem/compare/v1.0.2...v2.0.0-beta.2 "2.0.0-beta.2"
[2.0.0-beta.3]: https://github.com/Geuthur/aa-taxsystem/compare/v1.0.2...v2.0.0-beta.3 "2.0.0-beta.3"
[2.0.0-beta.4]: https://github.com/Geuthur/aa-taxsystem/compare/v1.0.2...v2.0.0-beta.4 "2.0.0-beta.4"
[2.0.0-beta.5]: https://github.com/Geuthur/aa-taxsystem/compare/v1.0.2...v2.0.0-beta.5 "2.0.0-beta.5"
[2.0.0-beta.6]: https://github.com/Geuthur/aa-taxsystem/compare/v1.0.2...v2.0.0-beta.6 "2.0.0-beta.6"
[2.0.1]: https://github.com/Geuthur/aa-taxsystem/compare/v2.0.0...v2.0.1 "2.0.1"
[2.0.2]: https://github.com/Geuthur/aa-taxsystem/compare/v2.0.1...v2.0.2 "2.0.2"
[2.0.2.1]: https://github.com/Geuthur/aa-taxsystem/compare/v2.0.2...v2.0.2.1 "2.0.2.1"
[3.0.0]: https://github.com/Geuthur/aa-taxsystem/compare/v2.0.2.1...v3.0.0 "3.0.0"
[3.0.1]: https://github.com/Geuthur/aa-taxsystem/compare/v3.0.0...v3.0.1 "3.0.1"
[3.0.2]: https://github.com/Geuthur/aa-taxsystem/compare/v3.0.1...v3.0.2 "3.0.2"
[3.0.3]: https://github.com/Geuthur/aa-taxsystem/compare/v3.0.2...v3.0.3 "3.0.3"
[3.0.4]: https://github.com/Geuthur/aa-taxsystem/compare/v3.0.3...v3.0.4 "3.0.4"
[4.0.0]: https://github.com/Geuthur/aa-taxsystem/compare/v3.0.4...v4.0.0 "4.0.0"
[4.0.1]: https://github.com/Geuthur/aa-taxsystem/compare/v4.0.0...v4.0.1 "4.0.1"
[4.0.2]: https://github.com/Geuthur/aa-taxsystem/compare/v4.0.1...v4.0.2 "4.0.2"
[5.0.0]: https://github.com/Geuthur/aa-taxsystem/compare/v4.0.2...v5.0.0 "v5.0.0"
[5.0.1]: https://github.com/Geuthur/aa-taxsystem/compare/v5.0.0...v5.0.1 "v5.0.1"
[5.0.2]: https://github.com/Geuthur/aa-taxsystem/compare/v5.0.1...v5.0.2 "v5.0.2"
[5.0.3]: https://github.com/Geuthur/aa-taxsystem/compare/v5.0.2...v5.0.3 "v5.0.3"
[5.0.4]: https://github.com/Geuthur/aa-taxsystem/compare/v5.0.3...v5.0.4 "v5.0.4"
[5.0.5]: https://github.com/Geuthur/aa-taxsystem/compare/v5.0.4...v5.0.5 "v5.0.5"
[5.0.6]: https://github.com/Geuthur/aa-taxsystem/compare/v5.0.5...v5.0.6 "v5.0.6"
[5.0.7]: https://github.com/Geuthur/aa-taxsystem/compare/v5.0.6...v5.0.7 "v5.0.7"
[5.1.0]: https://github.com/Geuthur/aa-taxsystem/compare/v5.0.7...v5.1.0 "v5.1.0"
[5.2.0]: https://github.com/Geuthur/aa-taxsystem/compare/v5.1.0...v5.2.0 "v5.2.0"
[5.3.0]: https://github.com/Geuthur/aa-taxsystem/compare/v5.2.0...v5.3.0 "v5.3.0"
[5.4.0]: https://github.com/Geuthur/aa-taxsystem/compare/v5.3.0...v5.4.0 "v5.4.0"
[5.4.1]: https://github.com/Geuthur/aa-taxsystem/compare/v5.4.0...v5.4.1 "v5.4.1"
[5.5.0]: https://github.com/Geuthur/aa-taxsystem/compare/v5.4.1...v5.5.0 "v5.5.0"
[5.6.0]: https://github.com/Geuthur/aa-taxsystem/compare/v5.5.0...v5.6.0 "v5.6.0"
[5.7.0]: https://github.com/Geuthur/aa-taxsystem/compare/v5.6.0...v5.7.0 "v5.7.0"
[5.7.1]: https://github.com/Geuthur/aa-taxsystem/compare/v5.7.0...v5.7.1 "v5.7.1"
[5.7.2]: https://github.com/Geuthur/aa-taxsystem/compare/v5.7.1...v5.7.2 "v5.7.2"
[5.8.0]: https://github.com/Geuthur/aa-taxsystem/compare/v5.7.2...v5.8.0 "v5.8.0"
[in development]: https://github.com/Geuthur/aa-taxsystem/compare/v5.8.0...HEAD "In Development"
[report any issues]: https://github.com/Geuthur/aa-taxsystem/issues "report any issues"
