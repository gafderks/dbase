#!/usr/bin/env bash
# Runs the application with fake data. The database and the uploaded files are stored in
# the folder demo, so the regular database is never used.
#
#   ./demo.sh          create the data if needed and start the application
#   ./demo.sh setup    only create the data if needed
#   ./demo.sh reset    delete the demo data and create it again
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

# Also in .vscode/launch.json
export DEBUG=on
export DATABASE_URL="sqlite:///$PWD/demo/db.sqlite3"
export MEDIA_ROOT="$PWD/demo/media"
export EMAIL_URL=consolemail://
export ALLOWED_HOSTS="localhost,127.0.0.1,[::1]"

setup() {
  mkdir -p demo
  pipenv run python manage.py migrate --verbosity 0
  pipenv run python manage.py createdemodata --if-empty
}

case "${1:-run}" in
  run)
    setup
    exec pipenv run python manage.py runserver "0.0.0.0:${PORT:-8001}"
    ;;
  setup) setup ;;
  reset)
    rm -rf demo
    setup
    ;;
  *)
    echo "Usage: $0 [run|setup|reset]" >&2
    exit 1
    ;;
esac
