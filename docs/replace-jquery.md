# Replacing jQuery and the material autocomplete

Status on 1 January 2027: steps 1 to 3 are done, the other steps are not started.

This document describes the plan for removing jQuery from the frontend, starting with the
material autocomplete. Two sets of bugs were found during the investigation: the dropdowns, which are
fixed, and the autocomplete, which are fixed as well.

## Summary

1. Fix the dropdowns by loading Bootstrap once per page. (Done)
2. Fix the bugs of the autocomplete and add browser tests. (Done)
3. Replace `corejs-typeahead` with our own component. (Done)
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

## Step 3: replace corejs-typeahead (done)

### Why

`corejs-typeahead` is a jQuery plugin whose last release is from January 2024. It uses
functions that jQuery 4 removed. jQuery could not be removed as long as it was used.

### Solution

We have our own component, as the matching, layout, custom materials and selection have to
be written with any library. A library would mainly save the keyboard, open/close and ARIA
code.

- `dbase/js/autocomplete.js` is the text field with the suggestions. It follows the ARIA
  combobox pattern.
- `dbase/js/materials.js` loads the materials and searches in them. They are kept in
  `localStorage` for up to a day, or until `materials_thumbprint` changes.

These alternatives were considered:

| Option | Size (gzip) | Assessment |
|---|---|---|
| `@algolia/autocomplete-core` | 11.9 KB | Best library: several sources, first result can be preselected |
| Awesomplete | 3.1 KB | No groups, closes when nothing matches |
| autoComplete.js | 4.2 KB | Does not preselect, Escape clears the field, does not escape HTML by default |
| Tom Select | 15.3 KB | Replaces the text field with its own control |
| accessible-autocomplete | 20.0 KB | Creates its own text field, no groups |

### Differences with typeahead

- A material of which the complete name was typed comes first. Before, "rope" could choose
  "big rope".
- Pressing Tab in a field that already has a material goes to the next field. Before, it
  chose the first suggestion, which could be another material.
- The arrow keys do not change the text until a suggestion is chosen.
- The rest of the name is not shown in grey behind the text anymore.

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
