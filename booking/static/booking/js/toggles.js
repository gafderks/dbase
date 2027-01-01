import { BootstrapToggle } from 'bootstrap5-toggle';

const SELECTOR = '[data-toggle=toggle][type=checkbox]';
const instances = new WeakMap();

/**
 * Turns the toggle checkboxes in the container into toggles.
 * Checkboxes that already are a toggle are left alone.
 */
export function initToggles(container) {
  for (const elem of container.querySelectorAll(SELECTOR)) {
    if (instances.has(elem)) {
      continue;
    }
    const toggle = new BootstrapToggle(elem, {
      onlabel: elem.dataset.on,
      offlabel: elem.dataset.off,
    });
    instances.set(elem, toggle);
    toggle.init()
      .then(() => {
        toggle.attach();
        // The toggle only wraps the checkbox once it is initialized
        elem.closest('.toggle').style.height = '2.5rem';
      })
      .catch(error => console.error('Failed to initialize toggle', error));
  }
}

/**
 * Switches all toggles in the container off.
 */
export function resetToggles(container) {
  for (const elem of container.querySelectorAll(SELECTOR)) {
    instances.get(elem)?.toggleOff();
  }
}
