<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="dbase/static/djr_theme/img/logo-dark.svg">
    <img src="dbase/static/djr_theme/img/logo.svg" alt="Logo of Stichting Dongense Jeugdraad" width="220">
  </picture>
</p>

DBASE
=====
![Build Status](https://github.com/gafderks/dbase/actions/workflows/test.yml/badge.svg)
[![Codacy branch grade](https://img.shields.io/codacy/grade/a1fbb314106646d8bcb8eb52563c7725/master?logo=codacy)](https://www.codacy.com/manual/gafderks/dbase)
[![Code Climate maintainability](https://img.shields.io/codeclimate/maintainability/gafderks/dbase?logo=code%20climate)](https://codeclimate.com/github/gafderks/dbase/maintainability)
[![Test Coverage](https://img.shields.io/codeclimate/coverage/gafderks/dbase)](https://codeclimate.com/github/gafderks/dbase/test_coverage)
[![Updates](https://pyup.io/repos/github/gafderks/dbase/shield.svg)](https://pyup.io/repos/github/gafderks/dbase/)
[![Snyk Vulnerabilities for GitHub Repo](https://img.shields.io/snyk/vulnerabilities/github/gafderks/dbase?logo=snyk)](https://snyk.io/test/github/gafderks/dbase)
[![time tracker](https://wakatime.com/badge/github/gafderks/dbase.svg)](https://wakatime.com/badge/github/gafderks/dbase)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![GitHub License](https://img.shields.io/github/license/gafderks/dbase)](https://github.com/gafderks/dbase/blob/master/LICENSE)

__Manager for material booking.__


Docker management
-----------------

1. Build the services using `docker-compose up --build`
2. After every update run migrations `docker-compose run web python manage.py migrate`
3. Add a super user using `docker-compose run web python manage.py createsuperuser`

Hosting platforms
-----------------
The Docker image (stage `runtime`) contains the whole application, including the static
files. It can run on any platform that supports Docker images and only needs a PostgreSQL
database and storage for the uploaded files at `/app/media`.

- All settings are environment variables, see `.env.example`. For a platform that handles
  HTTPS, set `HTTPS_ONLY`, `BEHIND_PROXY` and `SERVE_MEDIA` to `on`.
- The application listens on `PORT`, or on 8000 if it is not set.
- `/healthz` can be used for health checks.
- Run `python manage.py migrate` when deploying a new version.
- Nginx and Memcached are optional.

There are instructions for [Railway](deploy/railway/README.md),
[Kubernetes](deploy/kubernetes/README.md) and [Apache](#installation).

VS Code development container
-----------------------------

For day-to-day development, use the VS Code Dev Containers extension with Docker
Desktop (or another Docker Engine with Compose). Open this repository in VS Code
and run **Dev Containers: Reopen in Container** from the Command Palette. The
container installs the Python and npm development dependencies, builds frontend
assets, prepares the database, and collects static files on first creation.

The application source is mounted into the development container. Django and
the frontend build run from that editable source, while PostgreSQL and Memcached run as
separate Compose services.

In VS Code, run the task **DBase: first-time setup** once (**Tasks: Run Task** in the
Command Palette). After that, press F5 to start **DBase: run**. This also rebuilds the
frontend on every change and stops at breakpoints.

Run or debug tests from the **Testing** panel. The tests in `functional_tests` use Firefox,
which is part of the container, and are much slower than the others. They use the last
build of the frontend.

Without VS Code, start the Django development server in the container's terminal:

```bash
pipenv run python manage.py runserver 0.0.0.0:8000
```

Build frontend assets with `npm run build`. To rebuild them on every change, run
`npm run watch` in a second terminal and refresh the page. Check the scripts with
`npm run lint`.
Create a local administrator with
`pipenv run python manage.py createsuperuser`.

This source-mounted workflow is recommended over developing in the production
containers: the production Compose setup runs Gunicorn behind Nginx and uses
prebuilt assets, whereas the development container supports live code edits,
debugging, and the development dependencies. The separate production
`docker-compose.yml` remains unchanged.


Demo data
---------
To try out the application with realistic fake data, start **DBase: run with demo data**
in the **Run and Debug** panel of VS Code, or run `./demo.sh` in a terminal. Then open
<http://localhost:8001>. The first start takes a bit longer, because it creates the data.

The password of all users is `demo`:

| User | Role |
|---|---|
| `beheer@example.com` | Superuser, can also open the admin |
| `materiaal@example.com` | MB, sees the bookings of all groups |
| `lotte@example.com` | Leader of Groep 5-6 |
| `fleur@example.com`, `daan@example.com` | Leaders of the same group, Groep 3-4 |
| `nieuw@example.com` | Not in a group yet |

There is a leader for each of the other groups as well, see
`booking/management/demo_data.py`. There are events with every booking status.

The demo has its own database and uploaded files in the folder `demo`. To start over, run
the task **Demo: reset data** or `./demo.sh reset`. Also do this if the data is a few weeks
old, as the dates of the events are relative to the day on which the data was created.


Installation
-------------
1. Install required packages:
   ```bash
   $ sudo apt-get update
   $ sudo apt-get install software-properties-common python3.14 python3.14-venv python3.14-dev python3-pip apache2 libapache2-mod-wsgi-py3 libpq-dev
   $ sudo apt-get install libjpeg62 libjpeg62-dev zlib1g-dev memcached
   ```
2. Copy the source code to the deployment server. Or clone with `git clone https://github.com/gafderks/dbase.git`
3. From within the project directory create a virtual environment and install the project dependencies:
   ```bash
   $ pip install pipenv
   $ pipenv install
   ```
4. Copy the file `.env.example` to `.env` and fill in the settings.
5. Activate the virtual environment with `pipenv shell`.
6. Build the frontend with `npm ci && npm run build` (requires Node.js 24) and collect static files using
   `(dbase) $ python manage.py collectstatic`
7. Compile the translation files using `(dbase) $ python manage.py compilemessages`
8. Load the database configuration with `(dbase) $ python manage.py migrate`
9. Create a superuser account using `(dbase) $ python manage.py createsuperuser`
10. Import materials, categories, filters, roles and groups using 
   `(dbase) $ python manage.py creategroups && python manage.py importmaterial && python manage.py importfilters`
11. Set up the apache web server by copying the file `deploy/apache.conf` to 
   `/etc/apache2/sites-available/example.com.conf` and completing the variables at the top. Preferably setup SSL with 
   e.g. LetsEncrypt.

Material API
------------
`/booking/api/material` and `/booking/api/materialalias` are available for logged in
users. To give access to an external system, such as a webshop, set `MATERIAL_API_TOKEN`
in `.env` and supply it in one of these ways:

- header: `Authorization: Bearer <token>`
- URL: `/booking/api/material?format=woocommerce&token=<token>`

Prefer the header, as URLs may end up in log files.

Material descriptions
---------------------
Descriptions are sanitized when they are displayed or exported; the database keeps the
original HTML. Run `python manage.py checkdescriptions` to list any HTML in the existing
descriptions that is not displayed. The allowed HTML is defined in `booking/html.py`.

Roadmap
-------

##### Must have
- [X] Make games orderable
- [X] Export to Excel
- [X] Button material is not listed, put in comments. Material field nullable.
    - [X] MB can convert unlisted material into material

##### Should have 
- [X] Mobile check-off list that stores the check-off status in local storage.
    - [X] Hold checkbox for indeterminate state
    - [X] Check-all / uncheck all button
- [ ] User role for 'Bestuur' that can change users but not roles.
- [ ] Mijn Dongense Jeugdraad integration
- [ ] Details for parts of days, e.g. ~location~, times.
- [ ] Improve printing
- [ ] Prune default permissions that are not checked against, also update management import roles: https://docs.djangoproject.com/en/3.0/ref/models/options/#django.db.models.Options.default_permissions

##### Could have 
- [ ] Suggested material bookings. If you book 'Rambler' it suggests electricity cords.
- [ ] Enable simultaneous editing of bookings and games
- [X] Info button next to bookings for opening material info modal.
    - [X] For MB: include shortcut for altering material (e.g. category, GM)
- [ ] Contributors file
- [X] Camera app for quickly adding photos of materials
- [ ] Import games from other events
- [ ] Admin functionality for converting a Material into a MaterialAlias

##### Won't have  
