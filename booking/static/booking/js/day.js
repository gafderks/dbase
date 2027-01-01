import { parseElement } from 'dbase/dom';
import PartOfDay from './partofday.js';
import Game from './game.js';
import { updateScrollSpy } from './scroll-spy.js';

export default class Day {

  constructor(elem) {
    this._elem = elem;
    this._nav = elem.querySelector('.day-nav');
    this._partOfDays = [...elem.querySelectorAll('.part-of-day')]
      .map(partOfDay => new PartOfDay(partOfDay, this));
    Game.initCreateGameForm(this);
  }

  get elem() {
    return this._elem;
  }

  getPartOfDay(code) {
    return this._partOfDays.find(partOfDay => partOfDay.partOfDayCode === code);
  }

  sortGames(order, triggerGame) {
    for (const partOfDay of this._partOfDays) {
      partOfDay.sortGames(order, triggerGame);
    }
    updateScrollSpy();
  }

  updateNavigation(html) {
    const nav = parseElement(html);
    this._nav.replaceWith(nav);
    this._nav = nav;
    updateScrollSpy();
  }

}
