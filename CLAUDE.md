# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

DBASE is a Django application with which the groups of a Dutch youth organization book materials for the games of an event. The materials team (MB, "materiaalboeren") uses the same bookings as pick lists, and a webshop imports the material catalog.

## Commands

Python runs through pipenv (Python 3.14), the frontend needs Node.js 24. In the dev container, settings such as `DATABASE_URL` (PostgreSQL) are environment variables; elsewhere copy `.env.example` to `.env`.

```bash
pipenv run python manage.py runserver 0.0.0.0:8000
npm run build          # bundles JS/SCSS into build/; `npm run watch` rebuilds on changes
npm run lint           # ESLint
pipenv run black .     # CI checks formatting with black
./demo.sh              # app with fake data on port 8001, separate database in demo/ (`./demo.sh reset` recreates it)

# Tests
pipenv run python manage.py test --exclude-tag=functional --parallel   # unit tests, fast
pipenv run python manage.py test --tag=functional                      # Selenium with headless Firefox, takes minutes
pipenv run python manage.py test booking.tests.models.test_game        # one module; append .Class.test_method for one test

pipenv run python manage.py compilemessages --ignore .venv --ignore node_modules
```

- Run `npm run build` before functional tests after changing JS or SCSS: they use the last build. Do not rebuild while they run.
- `*.mo` files, `build/` and `static/` are not in git. Unit tests use the manifest static files storage, so they need `npm run build` and `manage.py collectstatic --noinput` once.
- The test database has a fixed name (`db.test.sqlite3`, also on PostgreSQL), so two test runs on the same database server collide. After an interrupted run, Django asks whether to delete the old test database, which fails without a terminal; `--noinput` deletes it without asking.

## Architecture

### Apps

- `booking`: the core. Has all domain models, including `Material` and `Category`, plus the event pages, JSON API and Excel exports.
- `catalog` (browsing materials) and `camera` (taking photos of materials) have no models of their own; they are views on the models of `booking`.
- `users`: custom user with email as login, groups and roles.
- `dbase`: project settings, base templates, shared JS/SCSS, middleware.

Import order in `booking/models/__init__.py` matters, as the models import each other from `booking.models`.

### Domain model

`Event` → `Game` (belongs to a group, a day and a part of day, with a manual `order`) → `Booking` (amount of a `Material`, or free text in `custom_material`).

- The booking status of an event follows from its dates and `locked`: not started → opened (from `booking_start`) → privileged (after `booking_end`) → locked (after `privileged_booking_end`). Booking before the start needs the same permission as on a locked event, `booking.book_on_locked_events`. `book_on_event` in `booking/rules.py` and `Event.objects.editable` both implement this, so keep them in sync.
- Deleting a user or material keeps the bookings: `pre_delete` receivers in `booking/models/` move them to a sentinel user of the same group, or turn them into custom material.
- The lists in the list view come from `ListViewFilter`. The enabled filters form an ordered pipeline: each booking ends up in the first list that matches, and leftovers, including all custom materials, in "Common materials". Filtering happens in Python, so prefetch `material__categories`.

### Groups, roles and permissions

- `users.Group` is the youth group or commission that a user belongs to (`user.group`). Django's own auth groups are called roles (`users.Role` is a proxy, `user.groups`). Do not mix these up.
- Object permissions use `django-rules`: predicates in `booking/rules.py` and `users/rules.py` are attached through `rules_permissions` in the `Meta` of the models, which extend `RulesModel`. The key `change` on `Booking` becomes `booking.change_booking`. Predicates build on ordinary Django permissions, such as `booking.view_others_groups_bookings`, that roles grant.
- Templates check with `{% has_perm 'booking.change_game' user game as ... %}`.
- Edit endpoints check the permission twice: on the original object, and again after form validation, because the form can move the object to another game, group or event.
- `is_staff` is a property based on the permission `users.view_admin`.

### Views

- Event pages extend `EventView`, which resolves the event and group from the URL and checks access. The group slug `all` means all groups and becomes `None` in code; no slug means the user's own group.
- `EventGameView` is for editing per game, `EventListView` shows the same bookings as lists. The Excel views in `booking/api/event.py` extend `EventListView`, so changes to its context also affect the exports.
- `booking/excel.py` adds text boxes and header logos to the xlsx by editing its XML, as openpyxl cannot write these.
- Pages with the navigation bar need `NavigationMixin`. It also shows a `UserAlertException` or `GroupPermissionError` raised in a view as an alert page; use these for messages to the user.

### API and frontend

There is no JS framework. Most of the endpoints for editing in `booking/api/` return JSON with server-rendered HTML: `{"success": true, "booking_html": ...}`, or `{"success": false, "form_html": ...}` with the crispy form including its errors. The classes in `booking/static/booking/js/` (`Day` → `PartOfDay` → `Game`/`List`, both a `BookingContainer` → `Booking`) swap this HTML into the page and attach the events again. So a template partial such as `booking-item.html` is used for the page load as well as for API responses, and its classes and `data-` attributes are relied on by the JS.

- `build.js` bundles `<app>/static/<app>/{js/app.js,css/app.scss}` with esbuild to `build/<app>/{js,css}/app.min.*`. Scripts import from other apps with an alias, e.g. `import { submit } from 'dbase/request'`. A new entry point or app has to be added to `build.js`.
- Form ids need to be unique, as a page has many copies of the same form; hence the `auto_id` with an id or uuid.
- The material autocomplete keeps all materials in local storage. `materials_thumbprint` from `NavigationMixin`, the last modification of any material, invalidates it.
- `/booking/api/material` and `/booking/api/materialalias` also accept `MATERIAL_API_TOKEN` instead of a login, for external systems such as the webshop (`?format=woocommerce`).

### Material descriptions

Descriptions are stored as entered and sanitized on output. Always use `material.safe_description`, never `description|safe`. The allowed HTML is in `booking/html.py`; `manage.py checkdescriptions` lists existing HTML that is not displayed.

## Conventions

- The source strings are in English and the site is in Dutch. Wrap text in gettext and add the Dutch translation to the `django.po` of the app; strings in JS go in `booking/locale/nl/LC_MESSAGES/djangojs.po`.
- Tests run in Dutch. Use the `@english` decorator from `tests/utils.py` when asserting on English text.
- Test data comes from the factories in `booking/tests/factories` and `users/tests/factories`. Functional tests extend `FunctionalTest` in `functional_tests/base.py` and use the page objects next to it.
- Commit messages follow Conventional Commits (`feat:`, `fix:`, `chore:`, ...). Pull requests go to `master`.

## Deployment

The last stage of the `Dockerfile` (`runtime`) has to stay last, as some platforms build the last stage by default. It serves static files with WhiteNoise, so Nginx and Memcached are optional. All settings are environment variables, documented in `.env.example`. See `deploy/` for Railway, Kubernetes and Apache.
