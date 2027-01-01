/**
 * The materials and aliases that the autocomplete searches in.
 *
 * They are stored in the browser, as it takes long to generate them. They are requested
 * again after a day, or when a material was changed.
 */

/* global materialsUrl, materialAliasesUrl, materialsThumbprint */

const MAX_AGE = 24 * 60 * 60 * 1000;
const STORAGE_PREFIX = 'autocomplete:';

const splitWords = text => text.toLowerCase().split(/\s+/).filter(Boolean);

function readStorage(url) {
  try {
    const { thumbprint, expires, items } = JSON.parse(
      window.localStorage.getItem(STORAGE_PREFIX + url)
    );
    return thumbprint === materialsThumbprint && expires > Date.now() ? items : null;
  } catch {
    // Nothing is stored, or it is not readable
    return null;
  }
}

function writeStorage(url, items) {
  try {
    window.localStorage.setItem(STORAGE_PREFIX + url, JSON.stringify({
      thumbprint: materialsThumbprint,
      expires: Date.now() + MAX_AGE,
      items,
    }));
  } catch (error) {
    // The storage is full or not available, so the next page requests them again
    console.warn('The materials could not be stored', error);
  }
}

/**
 * Removes what the previous autocomplete, typeahead, has stored.
 */
function removeOldStorage(url) {
  try {
    for (const key of ['data', 'protocol', 'thumbprint']) {
      for (const suffix of ['', '__ttl__']) {
        window.localStorage.removeItem(`__${url}__${key}${suffix}`);
      }
    }
  } catch {
    // The storage is not available
  }
}

class Source {

  constructor(url) {
    this._items = [];
    removeOldStorage(url);
    const stored = readStorage(url);
    this.isLoading = !stored;
    if (stored) {
      this._setItems(stored);
      this.loaded = Promise.resolve();
    } else {
      this.loaded = this._request(url)
        .catch(error => console.error(`${url} could not be loaded`, error))
        .finally(() => { this.isLoading = false; });
    }
  }

  async _request(url) {
    const response = await fetch(url);
    if (!response.ok) {
      throw new Error(`Status ${response.status}`);
    }
    const items = await response.json();
    this._setItems(items);
    writeStorage(url, items);
  }

  _setItems(items) {
    this._items = items.map(item => ({ item, words: splitWords(item.name) }));
  }

  /**
   * Returns the items that have a word starting with each of the words in the query. If
   * the query is a complete name, that item comes first.
   */
  search(query) {
    const parts = splitWords(query);
    if (parts.length === 0) {
      return [];
    }
    const isExact = ({ words }) => words.join(' ') === parts.join(' ');
    return this._items
      .filter(({ words }) => parts.every(part => words.some(word => word.startsWith(part))))
      .sort((a, b) => isExact(b) - isExact(a))
      .map(({ item }) => item);
  }
}

export const materials = new Source(materialsUrl);
export const materialAliases = new Source(materialAliasesUrl);

export const isLoading = () => materials.isLoading || materialAliases.isLoading;
export const loaded = Promise.all([materials.loaded, materialAliases.loaded]);
