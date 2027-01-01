import { hideTooltips } from 'dbase/dom';
import Game from './game.js';
import List from './list.js';

export default class PartOfDay {

  constructor(elem, day) {
    this._elem = elem;
    this._day = day;
    this._partOfDayCode = elem.dataset.partOfDay;

    for (const list of elem.querySelectorAll('.list')) {
      new List(list);
    }
    this._games = [...elem.querySelectorAll('.game')].map(game => new Game(game, this));
    this.sortGames(); // Sets the correct moving buttons
  }

  get partOfDayCode() {
    return this._partOfDayCode;
  }

  get day() {
    return this._day;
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
