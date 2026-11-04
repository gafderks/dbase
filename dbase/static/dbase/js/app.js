import $ from 'jquery';
import { Tooltip } from 'bootstrap';
import '@fortawesome/fontawesome-free/js/regular';
import '@fortawesome/fontawesome-free/js/solid';
import '@fortawesome/fontawesome-free/js/fontawesome';

import './ajax_csrf';

window.$ = window.jQuery = $;

$(function () {
  $('[data-bs-toggle="tooltip"]').each((i, elem) => {
    Tooltip.getOrCreateInstance(elem);
  });
});
