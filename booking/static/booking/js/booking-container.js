import { Collapse } from 'bootstrap';
import { initTooltips } from 'dbase/dom';
import Booking from './booking.js';

/**
 * A card with bookings, that is either a game or a list.
 */
export default class BookingContainer {

  /**
   * @param {HTMLElement} elem
   * @param {Booking[]} openBookings bookings that replace the same booking in the element
   */
  constructor(elem, openBookings) {
    this._setElem(elem, openBookings);
  }

  _setElem(elem, openBookings = []) {
    this._elem = elem;
    this._bookings = [...elem.querySelectorAll('.booking')].map(bookingElem => {
      const openBooking = openBookings.find(({ id }) => id === bookingElem.dataset.id);
      if (!openBooking) {
        return new Booking(bookingElem, this);
      }
      bookingElem.replaceWith(openBooking.elem);
      openBooking.container = this;
      return openBooking;
    });
    this._checkAllCheckbox = elem.querySelector('.check-all input');
    this._updateHeader();
    this.onBookingCheckboxChanged();
  }

  get elem() {
    return this._elem;
  }

  _toggleCollapse() {
    Collapse.getOrCreateInstance(this._elem.querySelector('.card-body'), {
      toggle: false
    }).toggle();
  }

  _attachEvents() {
    initTooltips(this._elem);
    // Toggle collapse
    this._elem.querySelector('.card-name')
      .addEventListener('click', () => this._toggleCollapse());
    // Checkbox
    this._elem.querySelector('.check-all label').addEventListener('dblclick', () => {
      window.getSelection().removeAllRanges(); // Remove accidental text selection
      this._checkAllCheckbox.indeterminate = true;
      this._setAllBookingCheckboxes('indeterminate');
    });
    this._checkAllCheckbox.addEventListener('change', () => {
      this._setAllBookingCheckboxes(this._checkAllCheckbox.checked);
    });
  }

  _setAllBookingCheckboxes(status) {
    for (const booking of this._bookings) {
      booking.checkboxStatus = status;
    }
  }

  /**
   * Hides the names of the columns if there are no bookings.
   */
  _updateHeader() {
    this._elem.querySelector('.bookings-table thead')
      .classList.toggle('d-none', this._bookings.length === 0);
  }

  // eslint-disable-next-line no-unused-vars
  onBookingChanged(booking, isOtherMaterial) {
    // Expected by Booking items
    // noop
  }

  addBooking(booking) {
    this._bookings.push(booking);
    this._elem.querySelector('.bookings-table tbody').append(booking.elem);
    this._updateHeader();
  }

  removeBooking(booking) {
    booking.elem.remove();
    this._bookings = this._bookings.filter(bk => bk.id !== booking.id);
    this._updateHeader();
  }

  onBookingCheckboxChanged() {
    const statuses = this._bookings.map(booking => booking.checkboxStatus);
    const areAll = status => statuses.length > 0 && statuses.every(s => s === status);
    this._checkAllCheckbox.indeterminate = areAll('indeterminate');
    if (!this._checkAllCheckbox.indeterminate) {
      this._checkAllCheckbox.checked = areAll(true);
    }
  }

}
