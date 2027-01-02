import Autocomplete from 'dbase/autocomplete';
import { initTooltips, parseElement } from 'dbase/dom';
import { request, submit } from 'dbase/request';

/* global gettext */

function getAutocomplete(form) {
  return Autocomplete.getAutocomplete(form.querySelector('.material-autocomplete'));
}

export default class Booking {

  constructor(elem, container) {
    this._elem = elem;
    this._container = container; // BookingContainer
    this._id = elem.dataset.id;
    this._attachEvents();
  }

  get id() {
    return this._id;
  }

  get elem() {
    return this._elem;
  }

  set container(container) {
    this._container = container;
  }

  get isFormOpen() {
    return this._elem.classList.contains('display-form');
  }

  get _materialName() {
    return this._elem.querySelector('.booking-name').textContent.trim();
  }

  get materialId() {
    return this._elem.dataset.materialId;
  }

  get gameId() {
    return this._elem.dataset.gameId;
  }

  get groupId() {
    return this._elem.querySelector('[data-group-id]')?.dataset.groupId;
  }

  /**
   * The amount is NaN if it is not numerical.
   */
  get amount() {
    return Number(this._elem.dataset.amount);
  }

  get stock() {
    return this._elem.dataset.stock;
  }

  get checkboxStatus() {
    return this._checkbox.indeterminate ? 'indeterminate' : this._checkbox.checked;
  }

  set checkboxStatus(status) {
    this._checkbox.indeterminate = status === 'indeterminate';
    if (status !== 'indeterminate') {
      this._checkbox.checked = status;
    }
    this._saveCheckboxStatus();
  }

  _attachFormEvents() {
    const form = this._elem.querySelector('form.booking-form');
    this._autocomplete = getAutocomplete(form);
    // Attach update method to update button
    form.addEventListener('submit', event => {
      event.preventDefault();
      this.update(form);
    });
    // Form reset button
    form.addEventListener('reset', () => this.toggleForm());
  }

  /**
   * Shows the form, and loads it first if this is the first time.
   */
  async _openForm() {
    if (!this._autocomplete) {
      const buttons = this._elem.querySelectorAll('.btn.edit-booking');
      // Prevents loading the form twice
      buttons.forEach(button => button.classList.add('disabled'));
      try {
        const response = await request(this._elem.dataset.formUrl);
        const data = await response.json();
        this._elem.querySelector('td.booking-form').innerHTML = data.form_html;
        this._attachFormEvents();
      } catch (error) {
        console.error('The form could not be loaded', error);
        window.alert(
          gettext('The form could not be loaded. Reload the page and try again.')
        );
        return;
      } finally {
        buttons.forEach(button => button.classList.remove('disabled'));
      }
    }
    // The field contains the id of the material, this changes it to the name. It also
    // removes changes that were canceled.
    this._autocomplete.reset();
    this.toggleForm();
  }

  _attachEvents() {
    // The form is loaded when it is opened
    this._autocomplete = undefined;
    // There are separate buttons for small and large screens
    for (const button of this._elem.querySelectorAll('.btn.edit-booking')) {
      button.addEventListener('click', () => this._openForm());
    }
    for (const button of this._elem.querySelectorAll('.delete-booking')) {
      button.addEventListener('click', () => {
        const modal = document.getElementById('deleteBookingModal');
        modal.querySelector('.booking-name').textContent = this._materialName;
        // This replaces the handler of the previous booking
        modal.querySelector('.confirm-delete').onclick = () => this.update(button);
      });
    }
    initTooltips(this._elem);
    // Checkboxes retrieve status
    this._checkbox = this._elem.querySelector('.booking-check input');
    this._retrieveCheckboxStatus();
    // Checkbox indeterminate on double click
    this._elem.querySelector('.booking-check label').addEventListener('dblclick', () => {
      window.getSelection().removeAllRanges(); // Remove accidental text selection
      this.checkboxStatus = 'indeterminate';
      this._container.onBookingCheckboxChanged();
    });
    this._checkbox.addEventListener('change', () => {
      this._saveCheckboxStatus();
      this._container.onBookingCheckboxChanged();
    });
  }

  toggleForm() {
    this._elem.classList.toggle('display-form');
  }

  async update(trigger) {
    const isDelete = trigger.classList.contains('delete-booking');
    const data = await submit(trigger, isDelete ? {} : this._autocomplete.formValues);
    if (!data) {
      return;
    }
    if (!data.success) {
      trigger.replaceWith(parseElement(data.form_html));
      // The form now shows the errors, make it work like the previous one
      const { selectedItem } = this._autocomplete;
      this._attachFormEvents();
      this._autocomplete.selectedItem = selectedItem;
    } else if (isDelete) {
      this._container.removeBooking(this);
    } else {
      const { materialId, _materialName: materialName } = this;
      const newElem = parseElement(data.booking_html);
      this._elem.replaceWith(newElem);
      this._elem = newElem;
      this._attachEvents();
      const isOtherMaterial = materialId !== this.materialId
        || materialName !== this._materialName;
      this._container.onBookingChanged(this, isOtherMaterial);
    }
  }

  static async create(form, game) {
    const autocomplete = getAutocomplete(form);
    const data = await submit(form, autocomplete.formValues);
    if (!data) {
      return;
    }
    if (!data.success) {
      form.replaceWith(parseElement(data.form_html));
      // The form now shows the errors, make it work like the previous one
      const newForm = Booking.initCreateBookingForm(game);
      getAutocomplete(newForm).selectedItem = autocomplete.selectedItem;
      return;
    }
    // Construct new booking and add it to the game
    game.addBooking(new Booking(parseElement(data.booking_html), game));
    // Reset the form, but keep the workweek for the next booking
    for (const field of form.querySelectorAll('[name=amount], [name=comment]')) {
      field.value = '';
    }
    autocomplete.reset();
    // Move cursor to the material field
    form.querySelector('.material-autocomplete').focus();
  }

  static initCreateBookingForm(game) {
    const form = game.elem.querySelector('.booking-form-create');
    // The form is only there if the user may add bookings
    if (form) {
      getAutocomplete(form);
      form.addEventListener('submit', event => {
        event.preventDefault();
        Booking.create(form, game);
      });
    }
    return form;
  }

  _retrieveCheckboxStatus() {
    const status = window.localStorage.getItem(this._checkbox.id);
    if (status !== null) {
      this.checkboxStatus = status === 'indeterminate' ? status : status === 'true';
    }
  }

  _saveCheckboxStatus() {
    window.localStorage.setItem(this._checkbox.id, this.checkboxStatus);
  }

}
