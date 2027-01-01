# Replacing jQuery and the material autocomplete

Status on 1 January 2027: steps 1 and 2 are done, the other steps are not started.

This document describes the plan for removing jQuery from the frontend, starting with the
material autocomplete. Two sets of bugs were found during the investigation: the dropdowns, which are
fixed, and the autocomplete, which are fixed as well.

## Summary

1. Fix the dropdowns by loading Bootstrap once per page. (Done)
2. Fix the bugs of the autocomplete and add browser tests. (Done)
3. Replace `corejs-typeahead` with our own component.
4. Replace the jQuery AJAX calls with a small `fetch` helper.
5. Convert the remaining scripts one at a time and remove jQuery.

Steps 1 to 3 are worthwhile by themselves. Steps 4 and 5 are optional cleanup.

## Step 1: fix the dropdowns (done)

### Problem

The event picker, the group picker and the category dropdowns in the catalog did not open.
The filter panel in the list view opened, but did not close again. This was found with the
demo data, but the cause is in the templates and does not depend on the data.

### Cause

These pages loaded two scripts that each contain a full copy of Bootstrap:

- `theme/blank.html` loads `dbase/js/app.min.js` in the block `scripts`.
- The page kept that script with `{{ block.super }}` and added its own, for example
  `booking/js/app.min.js`. That script already includes `dbase/app`.

Both copies responded to a click. The first opened the dropdown and the second closed it
immediately.

Tested in Firefox on the demo, with and without the extra `dbase/js/app.min.js`:

| Control | Both scripts | Only the script of the page |
|---|---|---|
| Event picker | opens and closes at once | works |
| Group picker | opens and closes at once | works |
| Category dropdowns in the catalog | open and close at once | work |
| Filter panel in the list view | opens, does not close | works |
| Material popup | works | works |

### Fix

`{{ block.super }}` was removed from the block `scripts` (not from `styles`) in:

- `booking/templates/booking/event/event.html`
- `camera/templates/camera/camera.html`
- `catalog/templates/catalog/material_list.html`
- `dbase/templates/theme/alert.html`

`catalog/templates/catalog/material_detail.html` already did this correctly. Pages without
their own script, such as the login page, keep using `dbase/js/app.min.js`.

`functional_tests/test_dropdowns.py` tests the pickers and the filter panel. New pages with
their own script must not use `{{ block.super }}` in the block `scripts` either.

## Step 2: fix and test the autocomplete (done)

The autocomplete is used in the booking forms and in the search field of the navigation.
The form could save a different material than the one that was shown, if the text was changed
without choosing a suggestion. This is fixed: the browser now asks to choose a material.
`functional_tests/test_autocomplete.py` covers this and should keep passing in step 3.

| Action | Result |
|---|---|
| Change or clear the text without choosing a material, in a new or existing booking | The browser asks to choose a material |
| Type part of a name and press Enter, Tab or the right arrow key | The first suggestion is chosen |
| Type an unknown material and press Enter, or click "request anyway" | The custom material is chosen. This only worked with the mouse before |
| Type an alias and press Enter | The material of the alias is chosen, not a custom material |

Custom materials are only offered once the materials are loaded. Before that, every material
seems to be unknown. Suggestions appear by themselves if the user types during the loading.

## Step 3: replace corejs-typeahead

### Why

`corejs-typeahead` is a jQuery plugin whose last release is from January 2024. It uses
functions that jQuery 4 removed, which `jquery-compat.js` puts back. jQuery cannot be removed
as long as it is used.

### Requirements

- Search in materials and aliases, shown as two groups. Choosing an alias selects its material.
- Match the start of each word, in any order: "tent big" finds "Big tent".
- Show the image, category and GM label. Escape all names.
- Enter chooses the first suggestion. The arrow keys, Tab and Escape keep working.
- Offer "request anyway" for unknown materials in booking forms, but not in the navigation.
  It must work with the keyboard as well.
- Clear the selection when the text changes, so that the form cannot be submitted with a
  material that is not shown.
- Stay a normal text field that shows the chosen name and can be reset.
- Open the material popup after choosing a material in the navigation.
- Work with screen readers, following the ARIA combobox pattern.

### Chosen approach

Recommended: write our own component behind the existing `Autocomplete` class, so that
`booking.js` barely changes. The matching, layout, custom materials and selection have to be
written with any library. A library would mainly save the keyboard, open/close and ARIA code.

| Option | Size (gzip) | Assessment |
|---|---|---|
| Own component | not built yet | Fits exactly, but we maintain it |
| `@algolia/autocomplete-core` | 11.9 KB | Best library: several sources, first result can be preselected |
| Awesomplete | 3.1 KB | No groups, closes when nothing matches |
| autoComplete.js | 4.2 KB | Does not preselect, Escape clears the field, does not escape HTML by default |
| Tom Select | 15.3 KB | Replaces the text field with its own control |
| accessible-autocomplete | 20.0 KB | Creates its own text field, no groups |

For comparison, `corejs-typeahead` is about 14 KB and jQuery about 27 KB.

### Also change

- **Storage:** the current version keeps the materials in `localStorage` for up to a day, or
  until `typeahead_thumbprint` changes. The new version needs something similar.
- **Tests:** `functional_tests/base.py` checks the storage key of typeahead, and
  `functional_tests/test_layout.py` refers to `.tt-hint`.
- **Styles:** `_autocomplete.scss`, `_booking.scss`, `_navigation.scss` and `theme/base.html` use `tt-` classes.
- **Cleanup:** remove `jquery-compat.js` and the dependency.

## Steps 4 and 5: remove jQuery

There are six `$.ajax` calls and one `$.get`. Replace them with one `fetch` helper that adds
the CSRF token, as `ajax_csrf.js` does now. Then convert the other scripts one at a time.

Points to watch:

- `fetch` does not fail on HTTP errors, so check `response.ok`.
- `.data()` converts values to numbers and booleans, `dataset` always returns text. This can
  break comparisons and sorting.
- jQuery ignores elements that do not exist, `querySelector` returns `null`.

jQuery 4 is a current version, so there is no hurry. Users will not notice this part.

## Checking the result

```bash
npm run lint
npm run build
pipenv run python manage.py test --exclude-tag=functional
pipenv run python manage.py test --tag=functional
```

Also try the event picker, group picker, filters and booking forms by hand with `./demo.sh`.
