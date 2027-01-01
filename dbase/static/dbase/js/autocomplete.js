import $ from 'jquery';
import { Modal } from 'bootstrap';

import './jquery-compat';
import Bloodhound from 'corejs-typeahead/dist/bloodhound.js';
import 'corejs-typeahead/dist/typeahead.jquery.js';


/*global materialsUrl, materialAliasesUrl, materialsThumbprint */
export const materialEngine = new Bloodhound({
  datumTokenizer: Bloodhound.tokenizers.obj.whitespace('name'),
  queryTokenizer: Bloodhound.tokenizers.whitespace,
  prefetch: {
    url: materialsUrl,
    thumbprint: materialsThumbprint,
  },
});

export const materialaliasEngine = new Bloodhound({
  datumTokenizer: Bloodhound.tokenizers.obj.whitespace('name'),
  queryTokenizer: Bloodhound.tokenizers.whitespace,
  prefetch: {
    url: materialAliasesUrl,
    thumbprint: materialsThumbprint,
  },
});

const loading = $.when(materialEngine.initialize(), materialaliasEngine.initialize());

/**
 * Creates a source of suggestions for typeahead. If the materials are still loading, the
 * suggestions appear once that is done. For this, typeahead requires a function with
 * three parameters.
 * @param find function that returns the suggestions for a query
 */
const createSource = find => (query, sync, async) => {
  if (loading.state() === 'pending') {
    sync([]);
    loading.always(() => async(find(query)));
  } else {
    sync(find(query));
    // There are no more suggestions, this shows the message if nothing was found
    async([]);
  }
};

function search(engine, query) {
  let results = [];
  // There is no remote source, so this is synchronous
  engine.search(query, found => { results = found; });
  return results;
}

// Escapes text for use in the HTML of the suggestions
const escape = text => $('<div>').text(text).html();

export default class Autocomplete {

  constructor($elem) {

    this._$elem = $elem;
    this._allowCustomMaterial = $elem.data('allowcustom');
    this._selected = {
      id: $elem.data('materialid'),
      name: $elem.data('materialname')
    };
    this._initial = this._selected;
    if (this._initial.id === '') {
      this.invalidate();
    }

    this._setup();
  }

  get selectedItem() {
    return this._selected;
  }

  invalidate() {
    this._$elem.get(0).setCustomValidity(this._$elem.data('invalidmessage') || 'invalid');
  }

  validate() {
    this._$elem.get(0).setCustomValidity('');
  }

  set selectedItem(obj) {
    this._selected = obj;
    this._$elem.typeahead('val', obj.name);
  }

  openModal(target) {
    // The modal reads the catalogUrl from the item
    Modal.getOrCreateInstance($(target).get(0)).show(this.selectedItem);
  }

  reset() {
    this._selected = this._initial;
    if (this._initial.name !== undefined) {
      this._$elem.typeahead('val', this._initial.name);
    } else {
      this._$elem.typeahead('val', '');
    }
    if (this._selected.id === '') {
      this.invalidate();
    } else {
      this.validate();
    }
  }

  _setup() {
    this._$elem.typeahead(
      {
        hint: true,
        highlight: true,
        minLength: 1,
        autoselect: true,
      }, {
        name: 'materials',
        source: createSource(query => search(materialEngine, query)),
        display: 'name',
        templates: {
          suggestion: e => {
            let imgHtml;
            if (e.images.length > 0) {
              imgHtml = `<div class="tt-suggestion-image float-end"><img src="${e.images[0]}"></div>`;
            } else {
              imgHtml = '<div class="tt-suggestion-image tt-suggestion-no-image"></div>';
            }
            return `<div class="clearfix">
                        ${imgHtml}
                        <div class="tt-suggestion-text">
                            <div class="tt-suggestion-name" data-id="${e.id}">${escape(e.name)}</div>
                            <div class="clearfix">
                                <div class="tt-suggestion-category">${(e.categories.length > 0 ? escape(e.categories[0]) : '')}</div>
                                ${(e.gm === true ? '<div class="tt-suggestion-gm">GM</div>' : '')}
                            </div>
                        </div>
                    </div>`;
          },
          // If custom materials are allowed, the last dataset shows this message
          empty: this._allowCustomMaterial ? undefined : () =>
            `<div class="clearfix tt-suggestion">
               <div class="tt-suggestion-name">${this._$elem.data('notfoundtext')}</div>
             </div>`
        }
      }, {
        name: 'materialaliases',
        source: createSource(query => search(materialaliasEngine, query)),
        display: 'name',
        templates: {
          suggestion: e => {
            let imgHtml;
            if (e.material.images.length > 0) {
              imgHtml = `<div class="tt-suggestion-image float-end"><img src="${e.material.images[0]}"></div>`;
            } else {
              imgHtml = '<div class="tt-suggestion-image tt-suggestion-no-image"></div>';
            }
            return `<div class="clearfix">
                        ${imgHtml}
                        <div class="tt-suggestion-text">
                            <div class="tt-suggestion-name" data-id="${e.material.id}">${escape(e.name)}</div>
                            <div class="tt-suggestion-alias">${escape(e.material.name)}</div>
                            <div class="clearfix">
                                <div class="tt-suggestion-category">${(e.material.categories.length > 0 ? escape(e.material.categories[0]) : '')}</div>
                                ${(e.material.gm === true ? '<div class="tt-suggestion-gm">GM</div>' : '')}
                            </div>
                        </div>
                    </div>`;
          }
        }
      }, {
        // Comes last, so that Enter prefers an alias over a custom material
        name: 'custom',
        source: createSource(query => this._findCustomMaterial(query)),
        display: 'name',
        templates: {
          suggestion: e =>
            `<div class="clearfix">
               <div class="tt-suggestion-name">${this._$elem.data('notfoundtext')}</div>
               <div class="clearfix">
                 <div class="tt-suggestion-category">${this._$elem.data('addcustomtext').replace('{}', () => escape(e.name))}</div>
               </div>
             </div>`
        }
      }
    );
    // Completing the text with Tab or the right arrow key selects the suggestion as well
    this._$elem.on('typeahead:select typeahead:autocomplete', (ev, suggestion) => {
      if (suggestion.material !== undefined) {
        suggestion = suggestion.material;
        this._$elem.typeahead('val', suggestion.name);
      }
      this._selected = suggestion;
      if (ev.type === 'typeahead:select' && this._$elem.data('bsTarget')) {
        this.openModal(this._$elem.data('bsTarget'));
      }
      this.validate();
    });
    this._$elem.on('input', () => this._onTextChanged());
  }

  /**
   * Suggests to request a custom material if there is no material with this name.
   */
  _findCustomMaterial(query) {
    const name = query.trim();
    if (!this._allowCustomMaterial || !name || search(materialEngine, query).length > 0) {
      return [];
    }
    // The id of a custom material is equal to its name
    return [{ id: name, name }];
  }

  /**
   * Prevents saving the selected material if the text shows something else.
   */
  _onTextChanged() {
    if (this._initial.id === undefined) {
      // Nothing needs to be selected in the search field of the navigation
      return;
    }
    if (this._selected.id !== '' && this._$elem.val() === String(this._selected.name)) {
      this.validate();
    } else {
      this.invalidate();
    }
  }

  static getAutocomplete($elem) {
    if ($elem.length > 1) {
      $elem = $elem.first();
    }
    let $typeahead = $elem.closest('span.twitter-typeahead');
    if ($typeahead.length > 0) {
      return $typeahead.data('autocomplete');
    } else {
      const ac = new Autocomplete($elem);
      // The $typeahead span is constructed by Autocomplete()
      $typeahead = $elem.closest('span.twitter-typeahead');
      $typeahead.data('autocomplete', ac);
      return ac;
    }
  }
}

$('.typeahead-materials').each((i, elem) => {
  Autocomplete.getAutocomplete($(elem));
});
