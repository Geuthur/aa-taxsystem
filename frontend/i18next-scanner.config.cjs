const fs = require("node:fs");

const { transformWithOxc } = require("vite");

module.exports = {
  input: [
    "src/**/*.{js,jsx,ts,tsx}",
    // Use ! to filter out files or directories
    "!src/**/*.spec.{js,jsx,ts,tsx}",
    "!src/i18n/**",
    "!**/node_modules/**",
  ],
  output: "./",
  options: {
    debug: true,
    func: {
      list: ["i18next.t", "i18n.t", "t"],
      extensions: [".js", ".jsx"],
    },
    trans: false,
    lngs: ["en"],
    ns: ["translation"],
    defaultLng: "en",
    defaultNs: "translation",
    // The scanner maintains only the English template (key as value). Other
    // languages are written by Weblate and hold only real translations.
    defaultValue: function (lng, ns, key) {
      return key;
    },
    resource: {
      loadPath: "i18n/{{lng}}/{{ns}}.json",
      savePath: "i18n/{{lng}}/{{ns}}.json",
      jsonIndent: 2,
      lineEnding: "\n",
    },
    nsSeparator: false, // namespace separator
    keySeparator: false, // key separator
    interpolation: {
      prefix: "{{",
      suffix: "}}",
    },
  },
  // The scanner only parses JavaScript, so Vite strips the types and JSX first.
  transform: function (file, enc, done) {
    if (!/\.tsx?$/.test(file.path) || file.path.endsWith(".d.ts")) {
      done();
      return;
    }
    transformWithOxc(fs.readFileSync(file.path, enc), file.path, { sourcemap: false })
      .then(({ code }) => {
        this.parser.parseFuncFromString(code);
        done();
      })
      .catch(done);
  },
};
