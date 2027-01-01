import $ from 'jquery';
import { Tooltip } from 'bootstrap';
import Autocomplete from 'dbase/autocomplete';
import { request, submit } from 'dbase/request';
import { initToggles, resetToggles } from './toggles.js';

/* global gettext */

export default class Booking {

  constructor($elem, container, id) {
    this._$elem = $elem;
    this._container = container; // BookingContainer
    this._id = id || $elem.data('id');
    this._$checkbox = this._$elem.find('.booking-check input');
    this._attachEvents();
  }

  get id() {
    return this._id;
  }

  get elem() {
    return this._$elem;
  }

  get material_id() {
    return this._$elem.data('material-id');
  }

  get material_name() {
    return this._$elem.data('material-name');
  }

  get game_id() {
    return this._$elem.data('game-id');
  }

  get group_id() {
    return this._$elem.find('[data-group-id]').data('group-id');
  }

  get amount() {
    return this._$elem.data('amount');
  }

  get stock() {
    return this._$elem.data('stock');
  }

  get checkboxStatus() {
    if (this._$checkbox.prop('indeterminate')) {
      return 'indeterminate';
    } else {
      return this._$checkbox.prop('checked');
    }
  }

  set checkboxStatus(status) {
    if (status === null) {
      // nothing
      return;
    } else if (status === 'true' || status === true) {
      this._$checkbox.prop('checked', true);
      this._$checkbox.prop('indeterminate', false);
    } else if (status === 'false' || status === false) {
      this._$checkbox.prop('checked', false);
      this._$checkbox.prop('indeterminate', false);
    } else if (status === 'indeterminate') {
      this._$checkbox.prop('indeterminate', true);
    } else {
      console.error('Unsupported status');
    }
    this._save_checkbox_status(status);
  }

  _attachFormEvents() {
    // Init autocomplete
    const $bookingForm = this._$elem.find('form.booking-form');
    this._autocomplete = Autocomplete.getAutocomplete($bookingForm.find('.material-autocomplete').get(0));
    // Attach update method to update button
    $bookingForm.on('submit', e => {
      e.preventDefault();
      this.update(e.currentTarget);
    });
    // Form reset button
    $bookingForm.on('reset', () => this.toggleForm());
    // Initialize toggle controls
    initToggles(this._$elem);
  }

  /**
   * Shows the form, and loads it first if this is the first time.
   */
  async _openForm() {
    const showForm = () => {
      // The field contains the id of the material, this changes it to the name. It also
      // removes changes that were canceled.
      this._autocomplete.reset();
      this.toggleForm();
    };
    if (this._autocomplete) {
      showForm();
      return;
    }
    const $elem = this._$elem;
    const $buttons = $elem.find('.btn.edit-booking');
    // Prevents loading the form twice
    $buttons.addClass('disabled');
    try {
      const response = await request($elem.data('form-url'));
      const data = await response.json();
      $elem.find('td.booking-form').html(data['form_html']);
      this._attachFormEvents();
    } catch (error) {
      console.error('The form could not be loaded', error);
      window.alert(
        gettext('The form could not be loaded. Reload the page and try again.')
      );
      return;
    } finally {
      $buttons.removeClass('disabled');
    }
    showForm();
  }

  _attachEvents() {
    // The form is loaded when it is opened
    this._autocomplete = undefined;
    // Booking edit button
    this._$elem.find('.btn.edit-booking').on('click', () => this._openForm());
    // Booking delete button
    this._$elem.find('.delete-booking').on('click', e => {
      const $modal = $('#deleteBookingModal');
      const bookingName = this._$elem.find('.booking-name').text();
      $modal.find('.booking-name').text(bookingName.trim());
      $modal.find('.confirm-delete').off('click').on('click', () => {
        this.update(e.currentTarget);
      });
    });
    // Tooltip
    this._$elem.find('[data-bs-toggle="tooltip"]').each((i, elem) => {
      Tooltip.getOrCreateInstance(elem);
    });
    // Checkboxes retrieve status
    this._retrieve_checkbox_status();
    // Checkbox indeterminate on double click
    this._$elem.find('.booking-check label').on('dblclick', () => {
      window.getSelection().removeAllRanges(); // Remove accidental text selection
      this._$checkbox.prop('indeterminate', true);
      this._save_checkbox_status('indeterminate');
      this._container.onBookingCheckboxChanged();
    });
    this._$elem.find('.booking-check input').on('change', () => {
      this._save_checkbox_status(this._$checkbox.prop('checked'));
      this._container.onBookingCheckboxChanged();
    });
  }

  toggleForm() {
    this._$elem.toggleClass('display-form');
  }

  async update(trigger) {
    const $trigger = $(trigger);
    const data = await submit(trigger, $trigger.is('form') ? this._autocomplete.formValues : {});
    if (!data) {
      return;
    }
    if (!(data['success'])) {
      $trigger.replaceWith(data['form_html']);
      // The form now shows the errors, make it work like the previous one
      const selectedItem = this._autocomplete.selectedItem;
      this._attachFormEvents();
      this._autocomplete.selectedItem = selectedItem;
    } else {
      if ($trigger.hasClass('booking-form-update')) {
        const $newBooking = $(data['booking_html']);
        this._$elem.replaceWith($newBooking);
        this._$elem = $newBooking;
        this._attachEvents();
        this._container.onBookingChanged(this);
      } else if ($trigger.hasClass('delete-booking')) {
        this.delete();
      }
    }
  }

  static async create(trigger, game) {
    const $trigger = $(trigger);
    const autocomplete = Autocomplete.getAutocomplete($trigger.find('.material-autocomplete').get(0));
    const data = await submit(trigger, autocomplete.formValues);
    if (!data) {
      return;
    }
    if (!(data['success'])) {
      $trigger.replaceWith(data['form_html']);
      // The form now shows the errors, make it work like the previous one
      const $form = Booking.initCreateBookingForm(game);
      const newAutocomplete = Autocomplete.getAutocomplete($form.find('.material-autocomplete').get(0));
      newAutocomplete.selectedItem = autocomplete.selectedItem;
    } else {
      // Construct new booking and add it to the game
      const newBooking = new Booking($(data['booking_html']), game);
      game.addBooking(newBooking);
      // Reset the form
      $trigger.find('[name=amount], [name=comment]').val('');
      resetToggles($trigger);
      autocomplete.reset();
      // Move cursor to the material field
      $trigger.find('.material-autocomplete').trigger('focus');
    }
  }

  static initCreateBookingForm(game) {
    const $form = game.elem.find('.booking-form-create');
    if ($form.length === 0) {
      // The user may not add bookings
      return $form;
    }
    Autocomplete.getAutocomplete($form.find('.material-autocomplete').get(0));
    $form.on('submit', e => {
      e.preventDefault();
      Booking.create(e.currentTarget, game);
    });
    initToggles($form);
    return $form;
  }

  _retrieve_checkbox_status() {
    this.checkboxStatus = window.localStorage.getItem(this._$checkbox.attr('id'));
  }

  _save_checkbox_status(status) {
    window.localStorage.setItem(this._$checkbox.attr('id'), status);
  }

  delete() {
    this._$elem.remove();
    this._container.removeBooking(this);
  }


}
