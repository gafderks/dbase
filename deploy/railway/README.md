# Deployment to Railway

The application does not depend on Railway: these steps only fill in the settings that are
described in [`.env.example`](../../.env.example). Other platforms that run a Docker image
can be set up in the same way.

## Services

1. Create a project with a **PostgreSQL** database.
2. Add a service for this repository. Railway finds the `Dockerfile` and builds its last
   stage. This contains everything, so Nginx and Memcached are not needed.
3. Attach a **volume** to the service with mount path `/app/media` for the uploaded files.
4. Set these options in the settings of the service:

   | Setting            | Value                                |
   |--------------------|--------------------------------------|
   | Pre-deploy command | `python manage.py migrate --noinput` |
   | Healthcheck        | HTTP, path `/healthz`                |

5. Set these variables:

   | Variable             | Value                                                    |
   |----------------------|----------------------------------------------------------|
   | `SECRET_KEY`         | see `.env.example` for generating a key                  |
   | `DATABASE_URL`       | `${{Postgres.DATABASE_URL}}`                             |
   | `ALLOWED_HOSTS`      | `${{RAILWAY_PUBLIC_DOMAIN}}`, add other domains with a comma |
   | `HTTPS_ONLY`         | `on`                                                     |
   | `BEHIND_PROXY`       | `on`                                                     |
   | `SERVE_MEDIA`        | `on`                                                     |
   | `RAILWAY_RUN_UID`    | `0`                                                      |
   | `MATERIAL_API_TOKEN` | only if a webshop reads the material API                 |
   | `SHOP_PRODUCT_URL_FORMAT`, `SHOP_SKU_OFFSET` | same as in the current installation |

   `RAILWAY_RUN_UID=0` is needed because volumes belong to root. The container gives the
   uploaded files to a normal user and then runs the application as that user.

   `PORT` is set by Railway. Do not set `DEBUG`.

6. Generate a domain in the network settings of the service.

If the database service has another name than `Postgres`, change `DATABASE_URL` accordingly.

## Email

Railway only allows sending email over SMTP on the Pro plan. On other plans, leave `ADMINS`
empty. Errors are always written to the log of the service.

## Moving an existing installation

Rehearse these steps before changing the DNS records. The commands use the
[Railway CLI](https://docs.railway.com/cli), and `$DATABASE_PUBLIC_URL` is the variable with
that name of the PostgreSQL service.

1. Stop users from making changes, e.g. by stopping the old web server.
2. Copy the database. Use a version of `pg_dump` and `pg_restore` that is not older than
   both databases.

   ```bash
   pg_dump --format=custom --no-owner --no-acl --file=dbase.dump "$OLD_DATABASE_URL"
   pg_restore --clean --if-exists --no-owner --no-acl --dbname="$DATABASE_PUBLIC_URL" dbase.dump
   ```

3. Copy the uploaded files to the volume. Check with `list` that folders such as `materials`
   are at the top level of the volume.

   ```bash
   railway volume files --volume <volume> upload ./media/materials /materials
   railway volume files --volume <volume> list /
   ```

   Repeat the first command for the other folders in `media`.

4. Redeploy the service. This runs the migrations and corrects the owner of the files.
5. Check logging in, the photos in the catalog, uploading a photo and the Excel export.
6. Add the domain to the service and to `ALLOWED_HOSTS`, and change the DNS records.
7. When everything works, set `HSTS_SECONDS` to `3600` and increase it later.

Set up [backups](https://docs.railway.com/volumes/backups) for the volumes of both the
database and the uploaded files.
