import '@fortawesome/fontawesome-free/js/regular';
import '@fortawesome/fontawesome-free/js/solid';
import '@fortawesome/fontawesome-free/js/fontawesome';

import { initColorMode } from './color-mode.js';
import { initTooltips } from './dom.js';

document.addEventListener('DOMContentLoaded', () => {
  initColorMode();
  initTooltips(document);
});
