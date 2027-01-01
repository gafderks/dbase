import { parseElement } from 'dbase/dom';
import { submit } from 'dbase/request';
import Booking from './booking.js';
import BookingContainer from './booking-container.js';

export default class Game extends BookingContainer {

  constructor(elem, partOfDay) {
    super(elem);
    this._partOfDay = partOfDay;
    this._partOfDayCode = elem.dataset.partOfDayCode;
    // The server returns the ids as numbers
    this._id = Number(elem.dataset.id);
    // After changing the order, sortGames needs to be called
    this.order = Number(elem.dataset.order);
    Booking.initCreateBookingForm(this);
    this._attachEvents();
  }

  get id() {
    return this._id;
  }

  set partOfDayCode(code) {
    if (code !== this._partOfDay.partOfDayCode) {
      // Get a reference to the day
      const day = this._partOfDay.day;
      // Remove the game from the current part of day
      this._partOfDay.removeGame(this);
      // Add the game to the new part of day
      this._partOfDay = day.getPartOfDay(code);
      this._partOfDay.addGame(this);
      this._partOfDayCode = code;
    }
  }

  _attachFormEvents() {
    const form = this._elem.querySelector('form.game-form');
    // Attach update method to update button
    form?.addEventListener('submit', event => {
      event.preventDefault();
      this.update(form);
    });
    // Form reset button
    form?.addEventListener('reset', () => this.toggleForm());
  }

  _attachEvents() {
    super._attachEvents();
    // Attach move method to move buttons
    for (const button of this._elem.querySelectorAll('.btn.move-game')) {
      button.addEventListener('click', event => {
        event.preventDefault();
        this.update(button);
      });
    }
    this._attachFormEvents();
    // Card edit button
    this._elem.querySelector('.btn.edit-game')
      ?.addEventListener('click', () => this.toggleForm());
    // Card delete button
    const deleteButton = this._elem.querySelector('.delete-game');
    deleteButton?.addEventListener('click', () => {
      const modal = document.getElementById('deleteGameModal');
      const gameName = this._elem.querySelector('.game-name').textContent;
      modal.querySelector('.game-name').textContent = gameName.trim();
      // This replaces the handler of the previous game
      modal.querySelector('.confirm-delete').onclick = () => this.update(deleteButton);
    });
  }

  toggleForm() {
    this._elem.querySelector('.card-header').classList.toggle('display-form');
  }

  static initCreateGameForm(day) {
    const form = day.elem.querySelector('.game-form-create');
    form?.addEventListener('submit', event => {
      event.preventDefault();
      Game.create(form, day);
    });
  }

  static async create(form, day) {
    const data = await submit(form);
    if (!data) {
      return;
    }
    if (!data.success) {
      form.replaceWith(parseElement(data.form_html));
      Game.initCreateGameForm(day);
      return;
    }
    // Construct new game and add it to the part of day
    const newGame = new Game(parseElement(data.game_html));
    newGame._partOfDay = day.getPartOfDay(newGame._partOfDayCode).addGame(newGame);
    // Reset the form
    for (const field of form.querySelectorAll('[name=name], [name=location]')) {
      field.value = '';
    }
    // Move cursor to the name field
    form.querySelector('[name=name]').focus();
    day.sortGames(data.order, newGame);
    day.updateNavigation(data.nav_html);
  }

  async update(trigger) {
    const data = await submit(trigger);
    if (!data) {
      return;
    }
    if (!data.success) {
      trigger.replaceWith(parseElement(data.form_html));
      this._attachFormEvents();
      return;
    }
    const day = this._partOfDay.day;
    if (trigger.classList.contains('game-form-update')) {
      const newElem = parseElement(data.game_html);
      this._elem.replaceWith(newElem);
      // The bookings are replaced as well
      this._setElem(newElem);
      this.order = Number(newElem.dataset.order);
      this.partOfDayCode = newElem.dataset.partOfDayCode;
      this._attachEvents();
      Booking.initCreateBookingForm(this);
    } else if (trigger.classList.contains('delete-game')) {
      this._partOfDay.removeGame(this);
    }
    day.updateNavigation(data.nav_html);
    day.sortGames(data.order, this);
  }

  updateMoveButtons(canMoveUp, canMoveDown) {
    this._elem.querySelector('.btn.move-game-up')?.classList.toggle('disabled', !canMoveUp);
    this._elem.querySelector('.btn.move-game-down')?.classList.toggle('disabled', !canMoveDown);
  }

  scrollTo() {
    this._elem.scrollIntoView({
      behavior: 'smooth',
      block: 'start'
    });
  }
}
