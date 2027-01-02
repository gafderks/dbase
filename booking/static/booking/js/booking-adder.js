import { request } from 'dbase/request';
import { parseElement } from 'dbase/dom';
import Booking from './booking.js';

/* global gettext */

/**
 * The button and the form for adding bookings to a part of day of the list view.
 */
export default class BookingAdder {

  constructor(elem, partOfDay) {
    this._elem = elem;
    this._partOfDay = partOfDay;
    this._button = elem.querySelector('button');
    this._formContainer = elem.querySelector('.add-booking-form');
    this._message = elem.querySelector('.add-booking-message');
    this._button.addEventListener('click', () => this._toggle());
  }

  get elem() {
    return this._elem;
  }

  set message(text) {
    this._message.textContent = text;
  }

  /**
   * Shows or hides the form, and loads it first if this is the first time.
   */
  async _toggle() {
    if (!this._formContainer.hasChildNodes()) {
      // Prevents loading the form twice
      this._button.disabled = true;
      try {
        const response = await request(this._elem.dataset.formUrl);
        const data = await response.json();
        this._formContainer.replaceChildren(parseElement(data.form_html));
        Booking.initCreateBookingForm(this);
      } catch (error) {
        console.error('The form could not be loaded', error);
        window.alert(
          gettext('The form could not be loaded. Reload the page and try again.')
        );
        return;
      } finally {
        this._button.disabled = false;
      }
    }
    const isOpen = this._formContainer.hidden;
    this._formContainer.hidden = !isOpen;
    this._button.setAttribute('aria-expanded', String(isOpen));
    if (isOpen) {
      const game = this._elem.querySelector('[name=game]');
      (game.value ? this._elem.querySelector('.material-autocomplete') : game).focus();
    }
  }

  /**
   * Called after saving a new booking. The server determines the list it belongs to.
   */
  addBooking(booking) {
    this._partOfDay.refreshLists(booking.id);
  }

}
