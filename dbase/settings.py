"""
Django settings for dbase project.

For more information on this file, see
https://docs.djangoproject.com/en/dev/topics/settings/

For the full list of settings and their values, see
https://docs.djangoproject.com/en/dev/ref/settings/
"""

import atexit
import logging
import shutil
import sys
import tempfile
from pathlib import Path

import environ

from dbase.mail import mailers_from_config

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve(strict=True).parent.parent

env = environ.Env(
    # set casting, default value
    DEBUG=(bool, False),
    CI=(bool, False),
    DOCKER_BUILD=(bool, False),
    DEBUG_TOOLBAR=(bool, False),
    ALLOWED_HOSTS=(list, ["127.0.0.1", "localhost", "[::1]"]),
    DATA_UPLOAD_MAX_MEMORY_SIZE=(int, 10485760),  # For uploading HD images
    MEMCACHE_LOCATIONS=(list, []),
    ADMINS=(list, []),
    SHOP_SKU_OFFSET=(int, 2000),
    SHOP_PRODUCT_URL_FORMAT=(str, None),
    MATERIAL_API_TOKEN=(str, ""),
    CSRF_TRUSTED_ORIGINS=(list, []),
    BEHIND_PROXY=(bool, False),
    HTTPS_ONLY=(bool, False),
    HSTS_SECONDS=(int, 0),
    SERVE_MEDIA=(bool, False),
    MEDIA_ROOT=(str, ""),
)
environ.Env.read_env(env_file=str(BASE_DIR / ".env"))

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = env("SECRET_KEY")

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = env("DEBUG")
DEBUG_TOOLBAR = env("DEBUG_TOOLBAR")

ALLOWED_HOSTS = env("ALLOWED_HOSTS")
CSRF_TRUSTED_ORIGINS = env("CSRF_TRUSTED_ORIGINS")

# SECURITY WARNING: only use behind a proxy that always sets this header itself
if env("BEHIND_PROXY"):
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

if env("HTTPS_ONLY"):
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = env("HSTS_SECONDS")


# Application definition

INSTALLED_APPS = [
    "dbase",
    "booking.apps.BookingConfig",
    "catalog.apps.CatalogConfig",
    "users.apps.UsersConfig",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "crispy_forms",
    "crispy_bootstrap5",
    "djmoney",
    "camera.apps.CameraConfig",
    "adminsortable",
    "django.contrib.humanize",
    "sorl.thumbnail",
    "django_filters",
    "rules.apps.AutodiscoverRulesConfig",
    "mptt",
    "django_mptt_admin",
]

MIDDLEWARE = [
    "dbase.middleware.HealthCheckMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",  # Compresses static files itself
    "dbase.middleware.CompressionMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

if DEBUG:
    INSTALLED_APPS += ["django_extensions"]
    if DEBUG_TOOLBAR:
        INSTALLED_APPS += ["debug_toolbar"]
        # The toolbar cannot be added to a page that is compressed already
        MIDDLEWARE.insert(
            MIDDLEWARE.index("dbase.middleware.CompressionMiddleware") + 1,
            "debug_toolbar.middleware.DebugToolbarMiddleware",
        )

ROOT_URLCONF = "dbase.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.template.context_processors.static",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "dbase.wsgi.application"


# Database
# https://docs.djangoproject.com/en/dev/ref/settings/#databases

if not env("DOCKER_BUILD"):
    DATABASES = {
        "default": {
            **env.db(),
            "TEST": {
                "NAME": str(BASE_DIR / "db.test.sqlite3"),
            },
        },
    }


# Password validation
# https://docs.djangoproject.com/en/dev/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

AUTHENTICATION_BACKENDS = (
    "rules.permissions.ObjectPermissionBackend",
    "django.contrib.auth.backends.ModelBackend",
)


# Internationalization
# https://docs.djangoproject.com/en/dev/topics/i18n/

LANGUAGE_CODE = "nl"

TIME_ZONE = "Europe/Amsterdam"

USE_I18N = True

USE_TZ = True

# The cache is only used for the details of thumbnails, which are stored in the database.
# Memcached is optional and saves database queries.
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.dummy.DummyCache",
    }
}
if env("MEMCACHE_LOCATIONS") and not (DEBUG or env("CI")):
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.memcached.PyMemcacheCache",
            "LOCATION": env("MEMCACHE_LOCATIONS"),
        }
    }

# The names in ADMINS are only for readability of the configuration
ADMINS = [x.split(":")[-1] for x in env("ADMINS")]
MAILERS = mailers_from_config(
    env.email_url("EMAIL_URL", default="smtp://user@:password@localhost:25")
)
SERVER_EMAIL = env("SERVER_EMAIL", default="system@{}".format(ALLOWED_HOSTS[0]))

# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/dev/howto/static-files/

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "static"
STATICFILES_FINDERS = (
    "django.contrib.staticfiles.finders.FileSystemFinder",
    "django.contrib.staticfiles.finders.AppDirectoriesFinder",
)
STATICFILES_DIRS = (BASE_DIR / "build",)
STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}

MEDIA_URL = "/media/"
MEDIA_ROOT = Path(env("MEDIA_ROOT") or BASE_DIR / "media")
# Whether the application serves uploaded files itself
SERVE_MEDIA = env("SERVE_MEDIA")
# Keep GIF and PNG images that are uploaded as the same format when thumbnailed
THUMBNAIL_PRESERVE_FORMAT = True

CRISPY_TEMPLATE_PACK = "bootstrap5"
CRISPY_ALLOWED_TEMPLATE_PACKS = ("bootstrap5",)

LOGIN_REDIRECT_URL = LOGOUT_REDIRECT_URL = "index"
LOGIN_URL = "users:login"

AUTH_USER_MODEL = "users.User"

LOCALE_PATHS = [BASE_DIR / "dbase" / "locale"]

DATA_UPLOAD_MAX_MEMORY_SIZE = env("DATA_UPLOAD_MAX_MEMORY_SIZE")

INTERNAL_IPS = ["127.0.0.1", "localhost"]

SHOP_SKU_OFFSET = env("SHOP_SKU_OFFSET")
SHOP_PRODUCT_URL_FORMAT = env("SHOP_PRODUCT_URL_FORMAT")

# Token for access to the material API without logging in. Empty disables the token.
MATERIAL_API_TOKEN = env("MATERIAL_API_TOKEN")

# Limits the currencies for rates
CURRENCIES = ("EUR",)

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "default": {
            "format": "[DJANGO] %(levelname)s %(asctime)s %(module)s "
            "%(name)s.%(funcName)s:%(lineno)s: %(message)s"
        },
    },
    "handlers": {
        "console": {
            "level": "INFO",
            "class": "logging.StreamHandler",
            "formatter": "default",
        }
    },
    "loggers": {
        "": {
            "handlers": ["console"],
            "level": "DEBUG",
            "propagate": True,
        }
    },
}

# These are settings instead of part of a test runner, because editors such as VS Code use
# their own test runner.
if sys.argv[1:2] == ["test"]:
    # Tests may not change the uploaded files
    MEDIA_ROOT = Path(tempfile.mkdtemp(prefix="dbase-test-media-"))
    atexit.register(shutil.rmtree, MEDIA_ROOT, ignore_errors=True)
    # A shared cache would mix up the thumbnails of tests that run in parallel
    CACHES["default"] = {"BACKEND": "django.core.cache.backends.dummy.DummyCache"}
    # Prevents reading all static files again for every test client
    WHITENOISE_AUTOREFRESH = True

# Setup logging for Sorl thumbnails
# according to https://sorl-thumbnail.readthedocs.io/en/latest/logging.html
from sorl.thumbnail.log import ThumbnailLogHandler  # Needs to have SECRET_KEY set

handler = ThumbnailLogHandler()
handler.setLevel(logging.ERROR)
logging.getLogger("sorl.thumbnail").addHandler(handler)

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
