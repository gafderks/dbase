/**
 * Switches between the color modes of Bootstrap:
 * https://getbootstrap.com/docs/5.3/customize/color-modes/
 *
 * The mode is 'light', 'dark' or 'auto', which follows the operating system. A script in
 * theme/blank.html applies the mode while the page loads, to prevent a flash of light.
 */
const STORAGE_KEY = 'theme';
const MODES = ['light', 'dark', 'auto'];

const systemPrefersDark = window.matchMedia('(prefers-color-scheme: dark)');

function getMode() {
  const stored = localStorage.getItem(STORAGE_KEY);
  return MODES.includes(stored) ? stored : 'auto';
}

function applyMode() {
  const mode = getMode();
  const isDark = mode === 'dark' || (mode === 'auto' && systemPrefersDark.matches);
  document.documentElement.dataset.bsTheme = isDark ? 'dark' : 'light';
}

function updateMenu() {
  const mode = getMode();
  for (const button of document.querySelectorAll('[data-color-mode]')) {
    const isActive = button.dataset.colorMode === mode;
    button.classList.toggle('active', isActive);
    button.setAttribute('aria-pressed', isActive);
  }
  for (const icon of document.querySelectorAll('[data-color-mode-icon]')) {
    icon.classList.toggle('d-none', icon.dataset.colorModeIcon !== mode);
  }
}

export function initColorMode() {
  for (const button of document.querySelectorAll('[data-color-mode]')) {
    button.addEventListener('click', () => {
      localStorage.setItem(STORAGE_KEY, button.dataset.colorMode);
      applyMode();
      updateMenu();
    });
  }
  updateMenu();

  systemPrefersDark.addEventListener('change', applyMode);
  // The mode was changed in another tab
  window.addEventListener('storage', event => {
    if (event.key === STORAGE_KEY) {
      applyMode();
      updateMenu();
    }
  });

  // Paper is always light
  window.addEventListener('beforeprint', () => {
    document.documentElement.dataset.bsTheme = 'light';
  });
  window.addEventListener('afterprint', applyMode);
}
