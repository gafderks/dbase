import 'dbase/app';

import 'dbase/autocomplete';
import Day from './day.js';
import { initScrollSpy } from './scroll-spy.js';
import 'catalog/catalog-modal';
import $ from 'jquery';

$('.day').each((i, elem) => {
  $(elem).data('day', new Day($(elem)));
});

initScrollSpy();
