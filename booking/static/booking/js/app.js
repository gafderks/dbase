import 'dbase/app';

import 'dbase/autocomplete';
import Day from './day.js';
import 'catalog/catalog-modal';
import $ from 'jquery';

$('.day').each((i, elem) => {
  $(elem).data('day', new Day($(elem)));
});

window.addEventListener('activate.bs.scrollspy', e => {
  $('.card-header-pills a').removeClass('active');
  $(e.relatedTarget).addClass('active');
});
