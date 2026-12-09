// Third Party
import { describe, expect, it } from "vitest";

// Translations
import en from "../../i18n/en/translation.json";

// Weblate (i18next JSON v4) merges `key_one`/`key_other` into one plural unit with the ID `key`.
// A plain `key` or an i18next v3 `key_plural` next to it shows up in Weblate as a duplicate string.
// The scanner writes `_plural` keys when it runs with an outdated i18next (run `npm ci`).
const PLURAL_SUFFIXES = ["_zero", "_one", "_two", "_few", "_many", "_other"];

describe("English translation template", () => {
  const keys = Object.keys(en);
  const keySet = new Set(keys);

  it("has no i18next v3 plural keys", () => {
    expect(keys.filter((key) => key.endsWith("_plural"))).toEqual([]);
  });

  it("has no plain key next to its plural forms", () => {
    expect(
      keys.filter((key) =>
        PLURAL_SUFFIXES.some((suffix) => keySet.has(`${key}${suffix}`)),
      ),
    ).toEqual([]);
  });
});
