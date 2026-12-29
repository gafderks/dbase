"""Gunicorn reads this file by default. Command line options take precedence."""

import os

wsgi_app = "dbase.wsgi"
bind = f"0.0.0.0:{os.environ.get('PORT') or 8000}"
workers = int(os.environ.get("WEB_CONCURRENCY") or 2)
# Threads keep the application available while a large file is sent to a slow client
threads = 4
timeout = 120
# Only needed for managing Gunicorn from another process
control_socket_disable = True
