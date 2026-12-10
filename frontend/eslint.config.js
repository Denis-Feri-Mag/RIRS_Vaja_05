import js from "@eslint/js";
import globals from "globals";
import react from "eslint-plugin-react";
import reactHooks from "eslint-plugin-react-hooks";
import reactRefresh from "eslint-plugin-react-refresh";

export default [
  { ignores: ["dist", "coverage"] },
  {
    files: ["**/*.{js,jsx}"],
    languageOptions: {
      ecmaVersion: 2023,
      sourceType: "module",
      globals: globals.browser,
      parserOptions: {
        ecmaFeatures: { jsx: true },
      },
    },
    settings: {
      react: { version: "detect" },
    },
    plugins: {
      react,
      "react-hooks": reactHooks,
      "react-refresh": reactRefresh,
    },
    rules: {
      ...js.configs.recommended.rules,
      ...react.configs.flat.recommended.rules,
      ...react.configs.flat["jsx-runtime"].rules,
      ...reactHooks.configs.recommended.rules,
      "react/prop-types": "off",
      // mozne napake in vzdrzljivost, prazen catch ujame no-empty
      "no-empty": ["error", { allowEmptyCatch: false }],
      "no-unreachable": "error",
      "no-useless-catch": "error",
      "no-unused-vars": ["error", { caughtErrors: "all" }],
      complexity: ["warn", 20],
      "max-depth": ["warn", 4],
      "react-refresh/only-export-components": [
        "warn",
        { allowConstantExport: true },
      ],
    },
  },
  {
    files: ["**/*.{test,spec}.{js,jsx}"],
    languageOptions: {
      globals: {
        ...globals.vitest,
      },
    },
    rules: {
      // testi ne smejo ostati izloceni ali preskoceni
      "no-restricted-properties": [
        "error",
        { object: "test", property: "only" },
        { object: "test", property: "skip" },
        { object: "it", property: "only" },
        { object: "it", property: "skip" },
        { object: "describe", property: "only" },
        { object: "describe", property: "skip" },
      ],
    },
  },
];
