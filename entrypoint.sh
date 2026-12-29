#!/bin/sh
set -e

# The image normally runs as appuser. Some platforms can only attach storage that belongs
# to root and need to start the container as root. In that case, give the uploaded files to
# appuser and continue as appuser.
if [ "$(id -u)" = "0" ]
then
    media="${MEDIA_ROOT:-/app/media}"
    mkdir -p "$media"
    find "$media" ! -user appuser -exec chown -h appuser:appuser {} +
    exec setpriv --reuid=appuser --regid=appuser --init-groups "$@"
fi

exec "$@"
