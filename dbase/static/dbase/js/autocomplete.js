import { Modal } from 'bootstrap';

import { createElement } from './dom.js';
import { isLoading, loaded, materialAliases, materials } from './materials.js';

const MAX_SUGGESTIONS = 5; // for materials and aliases each

const instances = new WeakMap();

/**
 * Returns the text with the start of the words underlined that match with the query.
 */
function highlight(text, query) {
  const parts = query.toLowerCase().split(/\s+/).filter(Boolean);
  const fragment = document.createDocumentFragment();
  // The spaces are kept as separate items
  for (const word of text.split(/(\s+)/)) {
    const lengths = parts
      .filter(part => word.toLowerCase().startsWith(part))
      .map(part => part.length);
    const length = Math.max(0, ...lengths);
    if (length > 0) {
      fragment.append(createElement('span', 'autocomplete-highlight', word.slice(0, length)));
    }
    fragment.append(word.slice(length));
  }
  return fragment;
}

/**
 * Text field that suggests materials. It follows the combobox pattern:
 * https://www.w3.org/WAI/ARIA/apg/patterns/combobox/
 */
export default class Autocomplete {

  static _count = 0;

  constructor(input) {
    this._input = input;
    this._allowCustomMaterial = input.dataset.allowcustom === 'true';
    // Nothing needs to be selected in the search field of the navigation
    this._isRequired = input.dataset.materialid !== undefined;
    this._initial = {
      id: input.dataset.materialid ?? '',
      name: input.dataset.materialname ?? '',
    };
    this._selected = this._initial;
    this._suggestions = [];
    this._active = -1; // index of the highlighted suggestion
    this._isOpen = false;

    this._createMenu();
    this._attachEvents();
    this._updateValidity();
  }

  get selectedItem() {
    return this._selected;
  }

  set selectedItem(item) {
    this._selected = item;
    this._input.value = item.name;
    this._close();
    this._updateValidity();
  }

  /**
   * The values for the form. The id of a custom material is equal to its name.
   */
  get formValues() {
    const { id, name } = this._selected;
    return id === name
      ? { material: '', custom_material: name }
      : { material: id, custom_material: '' };
  }

  reset() {
    this.selectedItem = this._initial;
  }

  _createMenu() {
    const input = this._input;
    const id = `autocomplete-${++Autocomplete._count}`;

    this._listbox = createElement('div', 'autocomplete-options');
    this._listbox.id = id;
    this._listbox.setAttribute('role', 'listbox');
    this._listbox.setAttribute('aria-label', input.getAttribute('aria-label') || input.title);
    // Screen readers only announce changes in an element that is always there
    this._status = createElement('div', 'visually-hidden');
    this._status.setAttribute('role', 'status');
    this._message = createElement('div', 'autocomplete-message', input.dataset.notfoundtext);
    this._message.setAttribute('aria-hidden', 'true');
    this._menu = createElement('div', 'autocomplete-menu', this._listbox, this._message);
    this._menu.hidden = true;

    const wrapper = createElement('div', 'autocomplete');
    input.replaceWith(wrapper);
    wrapper.append(input, this._menu, this._status);

    input.autocomplete = 'off';
    input.spellcheck = false;
    input.setAttribute('role', 'combobox');
    input.setAttribute('aria-autocomplete', 'list');
    input.setAttribute('aria-controls', id);
    input.setAttribute('aria-expanded', 'false');
  }

  _attachEvents() {
    this._input.addEventListener('input', () => {
      this._updateValidity();
      this._open();
    });
    this._input.addEventListener('focus', () => {
      // Otherwise Tab could replace a material that is already chosen
      if (this._input.value !== this._selected.name) {
        this._open();
      }
    });
    this._input.addEventListener('blur', () => this._close());
    this._input.addEventListener('keydown', event => this._onKeyDown(event));
    // Keeps the focus in the text field
    this._menu.addEventListener('mousedown', event => event.preventDefault());
    this._listbox.addEventListener('click', event => {
      const option = event.target.closest('[role=option]');
      if (option) {
        this._choose(this._suggestions[[...this._options].indexOf(option)]);
      }
    });
  }

  get _options() {
    return this._listbox.querySelectorAll('[role=option]');
  }

  _onKeyDown(event) {
    if (event.isComposing || event.ctrlKey || event.altKey || event.metaKey) {
      return;
    }
    const suggestion = this._suggestions[this._active];
    switch (event.key) {
      case 'ArrowDown':
      case 'ArrowUp':
        event.preventDefault();
        if (this._menu.hidden) {
          this._open();
        } else {
          this._moveActive(event.key === 'ArrowDown' ? 1 : -1);
        }
        break;
      case 'ArrowRight':
        // Completes the text if the cursor cannot move any further
        if (suggestion && !event.shiftKey
            && this._input.selectionStart === this._input.value.length) {
          this._choose(suggestion, false);
        }
        break;
      case 'Tab':
        // Go to the next field if there is nothing to complete
        if (suggestion && this._input.value !== suggestion.name) {
          event.preventDefault();
        }
        if (suggestion) {
          this._choose(suggestion, event.defaultPrevented);
        }
        break;
      case 'Enter':
        if (suggestion) {
          // Do not submit the form yet
          event.preventDefault();
          this._choose(suggestion);
        }
        break;
      case 'Escape':
        if (!this._menu.hidden) {
          // Only close the menu, by default this clears a search field
          event.preventDefault();
          this._close();
        }
        break;
    }
  }

  _updateValidity() {
    // Prevents saving the selected material if the text shows something else
    const isValid = !this._isRequired
      || (this._selected.id !== '' && this._input.value === this._selected.name);
    this._input.setCustomValidity(
      isValid ? '' : this._input.dataset.invalidmessage || 'invalid'
    );
  }

  _choose(suggestion, openModal = true) {
    // Choosing an alias selects its material
    this.selectedItem = suggestion.material ?? suggestion;
    const target = this._input.dataset.bsTarget;
    if (openModal && target) {
      // The modal reads the catalogUrl from the item
      Modal.getOrCreateInstance(document.querySelector(target)).show(this._selected);
    }
  }

  /**
   * Shows the suggestions for the text. If the materials are still loading, they appear
   * once that is done.
   */
  _open() {
    this._isOpen = true;
    if (isLoading()) {
      this._clear();
      loaded.then(() => {
        if (this._isOpen) {
          this._update();
        }
      });
    } else {
      this._update();
    }
  }

  _close() {
    this._isOpen = false;
    this._clear();
  }

  _clear() {
    this._suggestions = [];
    this._listbox.replaceChildren();
    this._show(false);
  }

  _update() {
    const query = this._input.value.trim();
    const found = materials.search(query);
    const groups = [
      ['materials', found.slice(0, MAX_SUGGESTIONS), item => this._createMaterial(item, query)],
      ['aliases', materialAliases.search(query).slice(0, MAX_SUGGESTIONS),
        item => this._createAlias(item, query)],
      // Comes last, so that Enter prefers an alias over a custom material
      ['custom',
        this._allowCustomMaterial && query && !found.length ? [{ id: query, name: query }] : [],
        item => this._createCustomMaterial(item)],
    ].filter(([, items]) => items.length > 0);

    this._suggestions = groups.flatMap(([, items]) => items);
    this._listbox.replaceChildren(...groups.map(([name, items, createContent]) => {
      const options = items.map(item => {
        const option = createElement('div', 'autocomplete-option', ...createContent(item));
        option.setAttribute('role', 'option');
        return option;
      });
      return createElement('div', `autocomplete-group autocomplete-${name}`, ...options);
    }));
    this._options.forEach((option, i) => { option.id = `${this._listbox.id}-${i}`; });
    this._show(query !== '');
  }

  _show(isVisible) {
    const isEmpty = this._suggestions.length === 0;
    this._menu.hidden = !isVisible;
    this._listbox.hidden = isEmpty;
    this._message.hidden = !isEmpty;
    this._status.textContent = isVisible && isEmpty ? this._message.textContent : '';
    this._input.setAttribute('aria-expanded', String(isVisible && !isEmpty));
    this._setActive(isEmpty ? -1 : 0);
  }

  _moveActive(step) {
    const count = this._suggestions.length;
    if (count > 0) {
      this._setActive((this._active + step + count) % count);
    }
  }

  _setActive(index) {
    this._active = index;
    this._options.forEach((option, i) => {
      option.classList.toggle('active', i === index);
      option.setAttribute('aria-selected', String(i === index));
    });
    if (index === -1) {
      this._input.removeAttribute('aria-activedescendant');
    } else {
      this._input.setAttribute('aria-activedescendant', this._options[index].id);
    }
  }

  _createMaterial(material, query, alias) {
    const text = createElement('div', 'autocomplete-text',
      createElement('div', 'autocomplete-name', highlight((alias ?? material).name, query)));
    if (alias) {
      text.append(createElement('div', 'autocomplete-alias', material.name));
    }
    const details = createElement('div', 'clearfix',
      createElement('div', 'autocomplete-category', material.categories[0] ?? ''));
    if (material.gm) {
      details.append(createElement('div', 'autocomplete-gm', 'GM'));
    }
    text.append(details);
    if (material.images.length === 0) {
      return [text];
    }
    const image = document.createElement('img');
    image.src = material.images[0];
    image.alt = '';
    return [createElement('div', 'autocomplete-image float-end', image), text];
  }

  _createAlias(alias, query) {
    return this._createMaterial(alias.material, query, alias);
  }

  _createCustomMaterial({ name }) {
    const text = createElement('div', 'autocomplete-category');
    // This text contains HTML, so the name needs to be escaped
    const escapedName = createElement('span', '', name).innerHTML;
    text.innerHTML = this._input.dataset.addcustomtext.replace('{}', () => escapedName);
    return [
      createElement('div', 'autocomplete-name', this._input.dataset.notfoundtext),
      createElement('div', 'clearfix', text),
    ];
  }

  /**
   * Returns the autocomplete of the text field, and creates it the first time.
   */
  static getAutocomplete(input) {
    if (!instances.has(input)) {
      instances.set(input, new Autocomplete(input));
    }
    return instances.get(input);
  }
}

document.querySelectorAll('.material-autocomplete').forEach(Autocomplete.getAutocomplete);
