# Mendhub

Mendhub connects people who have broken household items with volunteer fixers at local repair cafés.
Organisers publish repair events, visitors book a slot for an item, fixers with matching skills take it on,
and every repair gets a log, so the community can see what was saved from the landfill on the **Impact** page.

Built with Django 5.2, Django REST Framework, Celery and PostgreSQL (SQLite locally).

## Why Mendhub: Munich and Sofia

I split my life between two cities, Munich and Sofia, and Mendhub is built around both of them.
In Munich, repair cafés are an established part of neighbourhood life: volunteers meet regularly to fix lamps,
bikes and clothes, and it is normal to bring a broken toaster instead of buying a new one. In Sofia the same
idea is still growing, and a lot of repairable things simply end up in the bin.

That contrast is what makes me enthusiastic about this project. I wanted a tool that works the same in both places:
organisers in either city publish their café and events, people book their broken items in, and fixers log what they
repaired. The **Impact** page then makes the result visible in kilograms kept out of the landfill, which is the
easiest way to show neighbours, in Munich or in Sofia, that repairing is worth it.

## Features and pages

Everything below is reachable from the navigation bar, the footer, or a page linked from them.

| Page | URL | Who |
|---|---|---|
| Home with the next 3 upcoming events | `/` | anyone |
| Events: filter by city and date, sort; event detail with bookings and repair logs | `/events/` | anyone |
| Repair cafés: list, detail with the café's events | `/events/cafes/` | anyone |
| Items: search by text and skill, sort; item detail with its bookings | `/items/` | anyone |
| Fixer directory, filter by skill | `/fixers/` | anyone |
| Impact stats: items fixed, kg saved, outcomes, top cafés | `/items/impact/` | anyone |
| Public user profile | `/accounts/profile/<username>/` | anyone |
| Register (with role choice), log in, log out | `/accounts/...` | anonymous |
| Add, edit, delete a broken item (owner only) | `/items/new/` | logged in |
| Book an item into an event, My bookings, cancel a booking (owner only) | `/items/bookings/` | logged in |
| Edit my profile (bio, city, phone, avatar, skills) | `/accounts/profile/edit/` | logged in |
| Add, edit, delete a repair café or event (owner only) | `/events/cafes/new/`, `/events/new/` | Organisers |
| Write a repair log for a booking; log detail | `/items/bookings/<id>/log/` | Fixers who volunteer at that event |
| REST API (browsable) | `/api/` | anyone reads |
| Admin | `/admin/` | staff |

Every delete goes through a confirmation page. Custom 404 and 500 pages are in `templates/`.

### User groups

Groups are created with their permissions by a data migration (`accounts/migrations/0003_create_groups.py`)
and are visible in the admin.

- **Visitors** (no group): add their own items, book them into events, cancel their own bookings, edit their profile.
- **Organisers**: everything a visitor can do, plus create repair cafés and events, and edit or delete the ones they own.
  They pick the volunteer fixers for each event.
- **Fixers**: everything a visitor can do, plus write repair logs for bookings at events they volunteer at.
  The log's outcome updates the item's status (fixed, could not be fixed, or back to waiting when partly fixed).

At sign-up the user picks a role (bring items / fix things / organise events), which puts them in the matching group.
Anyone can pick Organiser: a known trade-off to keep the demo easy to try; a real deployment would let admins approve it.

## Project structure

| App | Responsibility | Models |
|-----|----------------|--------|
| `accounts` | Extended user, profile, registration, login, logout, profile pages | `User` (extends `AbstractUser`, unique email), `Profile` |
| `events` | Repair cafés (venues) and repair events, custom template filter and tag | `RepairCafe`, `RepairEvent` |
| `repairs` | Items, bookings, repair logs, impact page, Celery tasks | `Item`, `Booking`, `RepairLog` |
| `skills` | Repair skill categories, fixer directory | `Skill` |
| `api` | REST API (serializers, viewsets, `IsOwnerOrReadOnly` permission) | none |

`mendhub/` holds settings, root URLs, the Celery app and the shared `OwnerRequiredMixin`.
Templates live in `templates/` (one `base.html` with nav, footer and message partials).

Relationships:

- One-to-one: `Profile.user → User` (created automatically by a signal), `RepairLog.booking → Booking`
- Many-to-one: `RepairCafe.owner → User`, `RepairEvent.cafe → RepairCafe`, `Item.owner → User`,
  `Booking.item → Item`, `Booking.event → RepairEvent`, `RepairLog.fixer → User`
- Many-to-many: `RepairEvent.volunteers ↔ User`, `Item.skills_needed ↔ Skill`, `Profile.skills ↔ Skill`

Validation in the models: events must end after they start and new events must be in the future (also a database
check constraint), bookings must be for an event that hasn't started and has free capacity, one item only once per event,
only event volunteers can log repairs. The 9 forms (register, profile, café, event, item, booking, repair log, item search,
event filter) add labels, help texts, placeholders and custom error messages; the username, the item status, the event's
café after creation and the log's booking are disabled fields.

Skills are managed in the admin (`/admin/skills/skill/`).

## Dependencies

From [requirements.txt](requirements.txt), the main ones:

- `Django` 5.2 and `djangorestframework`
- `celery[redis]` with `redis` (background tasks, Redis broker)
- `psycopg` (PostgreSQL) and `dj-database-url` (reads `DATABASE_URL`)
- `gunicorn` (production web server) and `whitenoise` (serves static files)
- `pillow` (image uploads) and `python-dotenv` (loads `.env`)

## Local setup

Python 3.12.

```bash
git clone https://github.com/Zukipany/mendhub.git
cd mendhub
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Then add a few skills in `/admin/`, register users with different roles and try the flow:
organiser creates a café and an event, visitor adds an item and books it, fixer logs the repair.

Without `DATABASE_URL` the app uses SQLite. With `CELERY_TASK_ALWAYS_EAGER=True`, background tasks run inline,
so Redis is not needed locally, and emails are printed to the console.

### Sample `.env`

Copy of [.env.example](.env.example) with comments. Never commit `.env`.

```bash
# Long random string; Render generates one for you.
SECRET_KEY=change-me-to-a-long-random-string
# True only on your machine. False turns on HTTPS redirect, secure cookies and HSTS.
DEBUG=True
# Comma-separated host names the site answers to.
ALLOWED_HOSTS=localhost,127.0.0.1
# Comma-separated origins with scheme, e.g. https://mendhub.example.com (needed for forms behind a custom domain).
CSRF_TRUSTED_ORIGINS=
# Leave empty to use SQLite locally. Production: postgres://USER:PASSWORD@HOST:5432/DBNAME
DATABASE_URL=
# Redis URL for Celery.
CELERY_BROKER_URL=redis://localhost:6379/0
# True runs background tasks inline (no Redis needed locally). Set False in production.
CELERY_TASK_ALWAYS_EAGER=True
# Console backend prints emails to the terminal; use an SMTP backend to send real ones.
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
DEFAULT_FROM_EMAIL=noreply@mendhub.local
```

### Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `SECRET_KEY` | insecure dev key | Django's signing key. Always set it in production. |
| `DEBUG` | `True` | `False` in production; enables the HTTPS/HSTS settings below. |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` | Host names Django serves. Render's `RENDER_EXTERNAL_HOSTNAME` is added automatically. |
| `CSRF_TRUSTED_ORIGINS` | empty | Extra trusted origins for forms. The Render URL is added automatically. |
| `DATABASE_URL` | SQLite file | PostgreSQL connection string in production. |
| `CELERY_BROKER_URL` | `redis://localhost:6379/0` | Redis for Celery. |
| `CELERY_TASK_ALWAYS_EAGER` | `True` | `True` runs tasks inline without a worker. |
| `EMAIL_BACKEND` | console backend | Where emails go. |
| `DEFAULT_FROM_EMAIL` | `noreply@mendhub.local` | Sender address. |
| `SECURE_SSL_REDIRECT` | `True` | Only read when `DEBUG=False`. |
| `SECURE_HSTS_SECONDS` | `3600` | Only read when `DEBUG=False`. |

## Async tasks (Celery)

- **Booking confirmation email** (`repairs.tasks.send_booking_confirmation`): queued when a booking is created, with
  `transaction.on_commit`, so the worker only runs once the booking is saved in the database.
- **Daily reminder** (`repairs.tasks.send_event_reminders`): `CELERY_BEAT_SCHEDULE` runs it every day at 09:00
  (Europe/Berlin) and emails everyone whose item is booked into an event tomorrow.

Locally, `CELERY_TASK_ALWAYS_EAGER=True` runs tasks inline. With Redis running you can start a real worker:

```bash
celery -A mendhub worker --beat --loglevel info
```

## Deploy on Render

[render.yaml](render.yaml) is a Render Blueprint that creates everything in one go.

1. Push the repo to GitHub (public).
2. Background workers are a paid Render plan. To stay on the free plan, first delete the `mendhub-worker` service from
   `render.yaml`, set `CELERY_TASK_ALWAYS_EAGER` to `"True"` there, and push. Booking emails are then sent inline;
   the daily reminder needs the worker.
3. In Render: **New > Blueprint**, connect GitHub and pick this repo. Render reads `render.yaml` and creates
   - PostgreSQL (`mendhub-db`),
   - Key Value / Redis (`mendhub-redis`),
   - the web service `mendhub` (gunicorn),
   - the Celery worker `mendhub-worker` (worker + beat), unless you removed it.

   `SECRET_KEY` is generated, `DATABASE_URL` and `CELERY_BROKER_URL` are wired automatically, `DEBUG` is `False`.
4. Click **Apply**. Every deploy of the web service runs `pip install`, `collectstatic` and `migrate`.
5. `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` pick up Render's `RENDER_EXTERNAL_HOSTNAME` automatically;
   no host settings to edit.
6. Create the admin user from your own machine, because the free plan has no Shell. Copy the **External Database URL**
   of `mendhub-db` from the Render dashboard and run, with the virtual environment active:

   ```bash
   DATABASE_URL="<external database url>" python manage.py createsuperuser
   ```

   Then log in at `/admin/` on the live site and add some skills.
7. Smoke test: open the `.onrender.com` URL, register one user per role, create a café and an event,
   add an item, book it, and log the repair.

The free plan has no persistent disk: uploaded photos and avatars are lost on every redeploy or restart.
A free web service sleeps after 15 idle minutes (the next visit takes about a minute), and a free database expires after 30 days.
For real use, move media to object storage (e.g. S3). Static files are served by WhiteNoise.

## REST API

Browsable at `/api/` (linked in the footer). Log in through `/api-auth/login/` to write.

| Endpoint | Methods | Who |
|---|---|---|
| `/api/events/` | GET | anyone |
| `/api/items/` | GET, POST | anyone reads; logged-in users create (owner = you) |
| `/api/items/<id>/` | GET, PUT, PATCH, DELETE | anyone reads; only the owner changes or deletes |

## Security

- **CSRF**: Django's CSRF middleware; every form, including logout, posts with `{% csrf_token %}`.
- **SQL injection**: all queries go through the Django ORM, which uses parameterised SQL.
- **XSS**: templates auto-escape all output; no `|safe` on user content.
- **Parameter tampering**: owner checks on the server (`OwnerRequiredMixin`, `IsOwnerOrReadOnly`), so changing an id in
  the URL gives 403. Forms only offer your own cafés and items; the profile edit page uses `request.user`, not an id;
  read-only fields (`status`, `owner`) can't be set through forms or the API.
- **Secrets** only come from environment variables; `.env` is git-ignored.
- **HTTPS**: with `DEBUG=False`, HTTP redirects to HTTPS, cookies are secure-only, and HSTS is on.
  `python manage.py check --deploy` is clean with `DEBUG=False` and a long random `SECRET_KEY`.

## Tests

```bash
python manage.py test
```

45 tests cover: registration and group assignment, profile pages and edit rights, model validation (event dates,
capacity, double booking, volunteer-only logs), group permissions and owner-only edit/delete (403 for others),
filters, sorting and pagination, the custom template filter and tag, the custom 404 page, the impact numbers,
the REST API permissions, and both Celery emails (`mail.outbox`, `captureOnCommitCallbacks`).

## AI Usage

Tools: Claude (Claude Code).

Used for: project scaffolding, settings, the extended user model, models and validation, forms, class-based views,
templates and CSS, the REST API, the Celery tasks, the Render deployment config, tests and this README.
I wrote the concept and the build plan, and reviewed every generated file and adapted it to the Mendhub concept.

Example prompts and what changed after review:

- *"Add the Mendhub domain models: Skill, RepairCafe, RepairEvent, Item, Booking, RepairLog. Validate that events end after
  they start, new events are in the future and bookings respect capacity."* The first version also rejected edits to past
  events; I limited the future-date rule to new events so organisers can still correct old ones.
- *"Create Organisers and Fixers groups with different permissions in a data migration."* Permissions don't exist yet while
  migrations run, so the migration creates them first; checked by migrating forward, back and forward again.
- *"CRUD pages for cafés, events and items, owner-only edit and delete."* Added a shared `OwnerRequiredMixin` and tests that a
  non-owner gets 403 and the object survives.
- *"Custom 404 and 500 pages; test the 404 with DEBUG=False."* The 500 page was changed to stand alone (no `extends`, no
  template tags) so it still renders when the database or a context processor is what failed.
- *"Custom template filter `kg_saved` and inclusion tag `upcoming_events` (next 3 events) on the home page."* The first
  version printed `12.50 kg` because Decimal keeps trailing zeros; it now formats via float, and empty weights count as 0.
- *"Profile detail and edit pages using the existing ProfileForm; add a My profile link."* The edit view takes the profile
  from `request.user` instead of a pk in the URL, so nobody can edit someone else's profile by changing the address.
- *"Booking create page with BookingForm, a My bookings page and owner-only cancel with confirmation."* The generated cancel
  view only reset the item's status on cancel, so deleting an event left its items stuck on "booked". A `post_delete` signal
  on `Booking` now covers both cases, and a booking that already has a repair log can't be cancelled.
- *"Repair log create page for event volunteers, setting the item status from the outcome, plus a log detail page."* The
  model's volunteer check raised an error on `fixer`, a field the form doesn't show, which crashes the form; the view now
  refuses non-volunteers with 403 before the form is built, and "partly fixed" puts the item back to "waiting".
- *"Event filter by city and date with sorting, item sorting, a fixer directory by skill and an impact stats page."* The
  first impact page showed raw outcome codes like `not_fixable`; I mapped them to the model's choice labels in the view.
- *"DRF API under /api/: read-only events, items with an IsOwnerOrReadOnly permission, owner set from the request."* I
  made `status` read-only in the serializer too, otherwise the API would have let owners skip the booking/repair flow.
- *"Celery task that emails a booking confirmation, and a daily beat task that reminds owners of tomorrow's events."*
  The task is queued with `transaction.on_commit`, so the worker never looks up a booking that isn't saved yet; tests use
  `captureOnCommitCallbacks` and `mail.outbox`. Celery's Redis transport also needed `celery[redis]` in requirements.
- *"render.yaml with gunicorn, a Celery worker with beat, Postgres and Key Value; make check --deploy clean."* Uploaded
  photos returned 404 with `DEBUG=False`, because Django's `static()` helper only serves media in debug mode; media is now
  served by Django's `serve` view (fine at exam scale, object storage for real traffic). ALLOWED_HOSTS picks up Render's
  `RENDER_EXTERNAL_HOSTNAME` automatically.

How the output was reviewed: I read every diff before committing, ran the test suite after each change and tried the
pages in the browser. Where the generated code was wrong or too broad (examples above), I changed it and added a test
for the case.
