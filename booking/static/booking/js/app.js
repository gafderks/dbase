import 'dbase/app';

import 'dbase/autocomplete';
import Day from './day.js';
import { initScrollSpy } from './scroll-spy.js';
import 'catalog/catalog-modal';

for (const elem of document.querySelectorAll('.day')) {
  new Day(elem);
}

initScrollSpy();
