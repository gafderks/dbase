import { createElement, initTooltips, parseElement } from 'dbase/dom';
import BookingContainer from './booking-container.js';

/* global gettext, ngettext */

function createText(className, text, title) {
  const elem = createElement('div', `text-truncate ${className}`, text);
  elem.title = title;
  elem.dataset.bsToggle = 'tooltip';
  elem.dataset.bsPlacement = 'left';
  return elem;
}

export default class List extends BookingContainer {

  constructor(elem, partOfDay, openBookings) {
    super(elem, openBookings);
    this._partOfDay = partOfDay;
    this._groupOverlappingBookings();
    this._attachEvents();
  }

  onBookingChanged(booking, isOtherMaterial) {
    this._regroupBookings();
    if (isOtherMaterial) {
      // The booking may belong to another list now
      this._partOfDay.refreshLists(booking.id);
    }
  }

  hasBooking(id) {
    return this._bookings.some(booking => booking.id === id);
  }

  /**
   * Returns the bookings that the user is editing, for use in another list.
   */
  takeOpenBookings() {
    this._ungroupBookings();
    return this._bookings.filter(booking => booking.isFormOpen);
  }

  removeBooking(booking) {
    super.removeBooking(booking);
    this._regroupBookings();
  }

  /**
   * Returns the successive bookings of the same material, if there is more than one.
   */
  _findOverlappingBookings() {
    const sets = [];
    for (const booking of this._bookings) {
      // Skip bookings of custom materials
      if (!booking.materialId) {
        continue;
      }
      if (sets.at(-1)?.[0].materialId === booking.materialId) {
        sets.at(-1).push(booking);
      } else {
        sets.push([booking]);
      }
    }
    return sets.filter(set => set.length > 1);
  }

  _regroupBookings() {
    this._ungroupBookings();
    this._groupOverlappingBookings();
  }

  _ungroupBookings() {
    // Show booking duplicates again
    for (const elem of this._elem.querySelectorAll('.booking-duplicate')) {
      elem.classList.remove('booking-duplicate', 'd-none');
      elem.classList.add('d-flex');
    }
    // Remove handlers
    this._elem.querySelectorAll('.booking-duplicate-handler').forEach(elem => elem.remove());
  }

  _groupOverlappingBookings() {
    for (const duplicates of this._findOverlappingBookings()) {
      const handler = this._createHandler(duplicates);
      duplicates[0].elem.before(handler);
      for (const { elem } of duplicates) {
        elem.classList.add('booking-duplicate', 'd-none');
        elem.classList.remove('d-flex');
      }
      // Do not hide a form that the user is editing
      if (duplicates.some(booking => booking.isFormOpen)) {
        this._toggleGroup(handler, duplicates);
      }
    }
  }

  _toggleGroup(handler, duplicates) {
    handler.classList.toggle('open');
    for (const { elem } of duplicates) {
      elem.classList.toggle('d-flex');
      elem.classList.toggle('d-none');
    }
  }

  /**
   * Creates the row that shows the totals, and opens and closes the group of bookings.
   */
  _createHandler(duplicates) {
    const count = property => new Set(duplicates.map(booking => booking[property])).size;

    // Total number of materials, shows dots if some of the amounts is not numerical
    const amount = duplicates.reduce((total, booking) => total + booking.amount, 0);
    const amountText = Number.isNaN(amount) ? '...' : String(amount);
    const bookingsText = `${duplicates.length} ${gettext('bookings')}`;
    const numGames = count('gameId');
    let gamesText = `${numGames} ${ngettext('game', 'games', numGames)}`;
    // The group is only known if the list contains all groups
    if (duplicates.every(booking => booking.groupId !== undefined)) {
      const numGroups = count('groupId');
      gamesText = `${numGroups} ${ngettext('group', 'groups', numGroups)}, ${gamesText}`;
    }

    const { elem, stock } = duplicates[0];
    const material = elem.querySelector('.booking-material').cloneNode(true);
    // Remove the link to the material popup
    for (const link of material.querySelectorAll('[data-bs-target="#catalogModal"]')) {
      for (const name of ['data-bs-target', 'data-bs-toggle', 'data-catalog-item', 'role']) {
        link.removeAttribute(name);
      }
    }

    let amountCell;
    if (stock && stock !== '0') {
      const stockElem = createText('small text-body-secondary', ` ${stock}`, `${gettext('Stock')}: ${stock}`);
      stockElem.prepend(parseElement('<i class="fa-solid fa-store"></i>'));
      amountCell = createElement('td', 'col-2', createText('', amountText, amountText), stockElem);
    } else {
      amountCell = createElement('td', 'd-flex align-items-center col-2', amountText);
    }

    const handler = createElement('tr', 'booking booking-duplicate-handler d-flex flex-wrap',
      createElement('td',
        'booking-duplicate-dir col-auto ps-md-3 ps-sm-2 d-flex align-items-center',
        parseElement('<i class="fa-regular fa-folder fa-fw"></i>'),
        parseElement('<i class="fa-regular fa-folder-open fa-fw"></i>')
      ),
      material,
      amountCell,
      createElement('td', 'col-4 col-md',
        createText('', bookingsText, bookingsText),
        createText('small text-body-secondary', gamesText, gamesText)
      )
    );
    handler.addEventListener('click', () => this._toggleGroup(handler, duplicates));
    initTooltips(handler);
    return handler;
  }
}
