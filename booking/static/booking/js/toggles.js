import $ from 'jquery';
import { BootstrapToggle } from 'bootstrap5-toggle';

/**
 * Turns the toggle checkboxes in $container into toggles.
 * Checkboxes that already are a toggle are left alone.
 */
export function initToggles($container) {
  $container.find('[data-toggle=toggle][type=checkbox]').each((i, elem) => {
    if ($(elem).data('toggle-instance')) {
      return;
    }
    const toggle = new BootstrapToggle(elem, {
      onlabel: $(elem).data('on'),
      offlabel: $(elem).data('off'),
    });
    $(elem).data('toggle-instance', toggle);
    toggle.init()
      .then(() => {
        toggle.attach();
        // The toggle only wraps the checkbox once it is initialized
        $(elem).closest('.toggle').css({ height: '2.5rem' });
      })
      .catch(error => console.error('Failed to initialize toggle', error));
  });
}

/**
 * Switches all toggles in $container off.
 */
export function resetToggles($container) {
  $container.find('[data-toggle=toggle][type=checkbox]').each((i, elem) => {
    $(elem).data('toggle-instance')?.toggleOff();
  });
}
