#!/usr/bin/env bash
# Test the database upgrade of Tax System from Alliance Auth 5 to Alliance Auth 6.
#
#   1. AA 5: migrate a fresh database with the migrations of the last release
#      (skipped if there is no release tag or it has no migrations of the app)
#   2. AA 5: migrate to the current migrations and seed test data
#   3. AA 6: migrate the same database, check for missing migrations
#      and verify that the test data is unchanged
#
# Run from the repository root. CI uses MariaDB (testauth settings default).
# Locally, run with USE_MYSQL=False to use a throwaway SQLite file instead.
# Step 1 temporarily replaces the migrations of the app; the script restores it.
set -euo pipefail

APP=taxsystem
# Apps installed only in the AA 5 test settings (no release for AA 6 yet).
# Alliance Auth 6 refuses to switch primary keys while migrations of apps that are
# not installed exist, so these are uninstalled (migrate <app> zero) before step 3.
AA5_ONLY_APPS=""
MIGRATIONS="$APP/migrations"
AA5=.tox/allianceauth-latest/bin/python
AA6=.tox/allianceauth-development/bin/python
AA5_SETTINGS=testauth.settings.local
AA6_SETTINGS=testauth.settings.development.local
SNAPSHOT="$(mktemp)"
SQLITE_DB=alliance_auth.sqlite3
RELEASE_TAG="${RELEASE_TAG:-$(git describe --tags --abbrev=0 2>/dev/null || true)}"

cleanup() {
    rm -rf "$MIGRATIONS"
    git checkout HEAD -- "$MIGRATIONS"
    rm -f "$SNAPSHOT"
    if [ -n "${USE_MYSQL:-}" ]; then rm -f "$SQLITE_DB"; fi
}
trap cleanup EXIT

if [ -n "$(git status --porcelain -- "$MIGRATIONS")" ]; then
    echo "Uncommitted changes in $MIGRATIONS, aborting." >&2
    exit 1
fi
if [ -n "${USE_MYSQL:-}" ]; then rm -f "$SQLITE_DB"; fi

aa5() { DJANGO_SETTINGS_MODULE=$AA5_SETTINGS "$AA5" "$@"; }
# AA 6 asks for a backup confirmation before switching the primary keys
aa6() { AA_V6_CONFIRM_MIGRATION=1 DJANGO_SETTINGS_MODULE=$AA6_SETTINGS "$AA6" "$@"; }

echo "::group::Create tox environments"
tox run -e allianceauth-latest,allianceauth-development --notest
echo "::endgroup::"

if [ -n "$RELEASE_TAG" ] && git cat-file -e "$RELEASE_TAG:$MIGRATIONS" 2>/dev/null; then
    START="$RELEASE_TAG"
    echo "::group::1. AA 5: migrate with the migrations of $RELEASE_TAG"
    rm -rf "$MIGRATIONS"
    git checkout "$RELEASE_TAG" -- "$MIGRATIONS"
    aa5 -m django migrate --noinput
    echo "::endgroup::"
else
    START="the current migrations"
    echo "1. Skipped: no release tag with $MIGRATIONS (tag: ${RELEASE_TAG:-none})"
fi

echo "::group::2. AA 5: migrate to the current migrations and seed test data"
rm -rf "$MIGRATIONS"
git checkout HEAD -- "$MIGRATIONS"
aa5 -m django migrate --noinput
aa5 -m django showmigrations eveonline "$APP"
aa5 .github/scripts/aa6_migration_check.py seed "$SNAPSHOT"
echo "::endgroup::"

for app in $AA5_ONLY_APPS; do
    echo "::group::Uninstall $app (AA 5 only) before the upgrade"
    aa5 -m django migrate "$app" zero --noinput
    echo "::endgroup::"
done

echo "::group::3. AA 6: migrate the same database and verify the data"
aa6 -m django migrate --noinput
aa6 -m django migrate --check
aa6 -m django makemigrations --check --dry-run "$APP"
aa6 -m django showmigrations eveonline "$APP"
aa6 .github/scripts/aa6_migration_check.py verify "$SNAPSHOT"
echo "::endgroup::"

echo "Upgrade from $START (AA 5) to the current code (AA 6) passed."
