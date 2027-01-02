import { hideTooltips, parseElement } from 'dbase/dom';
import { request } from 'dbase/request';
import BookingAdder from './booking-adder.js';
import Game from './game.js';
import List from './list.js';

/* global gettext */

export default class PartOfDay {

  constructor(elem, day) {
    this._elem = elem;
    this._day = day;
    this._partOfDayCode = elem.dataset.partOfDay;

    this._lists = [...elem.querySelectorAll('.list')].map(list => new List(list, this));
    this._numRefreshes = 0;
    // The button is only there if the user may add bookings
    const adder = elem.querySelector('.add-booking');
    this._adder = adder && new BookingAdder(adder, this);
    this._games = [...elem.querySelectorAll('.game')].map(game => new Game(game, this));
    this.sortGames(); // Sets the correct moving buttons
  }

  get partOfDayCode() {
    return this._partOfDayCode;
  }

  get day() {
    return this._day;
  }

  /**
   * Loads the lists again, such that a booking that was saved appears in the right list.
   */
  async refreshLists(bookingId) {
    const refresh = ++this._numRefreshes;
    let data;
    try {
      const response = await request(this._elem.dataset.listsUrl);
      data = await response.json();
    } catch (error) {
      console.error('The lists could not be loaded', error);
      window.alert(
        gettext('The booking was saved, but the lists could not be updated. Reload the page.')
      );
      return;
    }
    if (refresh !== this._numRefreshes) {
      return; // There is a newer request
    }

    // Keep the forms that the user is still editing
    const openBookings = this._lists.flatMap(list => list.takeOpenBookings());
    for (const { elem } of this._lists) {
      hideTooltips(elem);
      elem.remove();
    }
    const newElems = [...parseElement(`<div>${data.lists_html}</div>`).children];
    this._elem.querySelector('h5').after(...newElems);
    this._lists = newElems.map(elem => new List(elem, this, openBookings));
    this._day.updateNavigation(data.nav_html);

    if (this._adder) {
      const isShown = this._lists.some(list => list.hasBooking(bookingId));
      this._adder.message = isShown
        ? '' : gettext('The booking was saved, but the current filter hides it.');
    }
  }

  addGame(game) {
    this._games.push(game);
    this._elem.append(game.elem);
    return this;
  }

  removeGame(game) {
    game.elem.remove();
    this._games = this._games.filter(g => g.id !== game.id);
  }

  sortGames(order, triggerGame) {
    // Assign the new order to each of the game objects
    if (order !== undefined) {
      for (const [gameId, gameOrder] of order) {
        const game = this._games.find(game => game.id === gameId);
        if (game) {
          game.order = gameOrder;
        }
      }
    }
    // Sort the games in this._games on the order
    this._games.sort((a, b) => a.order - b.order);
    hideTooltips(this._elem);
    // Update the games in the DOM
    for (const [i, game] of this._games.entries()) {
      game.updateMoveButtons(i > 0, i < this._games.length - 1);
      this._elem.append(game.elem);
    }
    // Scroll to the game that triggered the sorting
    triggerGame?.scrollTo();
  }

}
