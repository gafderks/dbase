import js from '@eslint/js';
import globals from 'globals';

export default [
  { ignores: ['.venv/', 'build/', 'media/', 'static/'] },
  js.configs.recommended,
  {
    files: ['*/static/**/*.js'],
    languageOptions: { globals: globals.browser },
  },
  {
    files: ['*.js'],
    languageOptions: { globals: globals.node },
  },
];
