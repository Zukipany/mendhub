# Mendhub

Mendhub connects people who have broken household items with volunteer fixers at local repair cafés.
Organisers publish repair events, visitors book a slot for an item, fixers with matching skills take it on,
and every repair gets a log, so the community can see what was saved from the landfill.

> Work in progress. See [PLAN.md](PLAN.md) for the build schedule.

## Apps

| App | Responsibility |
|-----|----------------|
| `accounts` | Extended `User` model, `Profile`, registration, login, logout |
| `events` | Repair cafés (venues) and repair events |
| `repairs` | Items brought for repair, bookings and repair logs |
| `skills` | Repair skill categories that fixers have and items need |
| `api` | REST API built with Django REST Framework |

## Local setup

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

Without `DATABASE_URL` the app uses SQLite. With `CELERY_TASK_ALWAYS_EAGER=True`, background tasks run inline,
so Redis is not needed locally.

## Environment variables

See [.env.example](.env.example). Never commit `.env`.

## Deploy on Render

[render.yaml](render.yaml) is a Render Blueprint that creates everything in one go.

1. Push the repo to GitHub.
2. In Render: **New > Blueprint**, connect GitHub and pick this repo. Render reads `render.yaml` and creates
   Postgres (`mendhub-db`), Key Value/Redis (`mendhub-redis`), the web service (gunicorn) and the Celery worker
   (worker + beat). `SECRET_KEY` is generated, `DATABASE_URL` and `CELERY_BROKER_URL` are wired automatically.
3. Every deploy runs `pip install`, `collectstatic` and `migrate`.
4. No paid worker? Delete the worker service and set `CELERY_TASK_ALWAYS_EAGER=True` on the web service,
   so emails are sent inline.
5. Open the web service's **Shell** and run `python manage.py createsuperuser`; add users to the
   **Organisers** or **Fixers** group in `/admin/`.
6. Smoke test: open the `.onrender.com` URL, register, add an item and book it.

## REST API

Browsable at `/api/` (linked in the footer). Log in through `/api-auth/login/` to write.

| Endpoint | Methods | Who |
|---|---|---|
| `/api/events/` | GET | anyone |
| `/api/items/` | GET, POST | anyone reads; logged-in users create (owner = you) |
| `/api/items/<id>/` | GET, PUT, PATCH, DELETE | anyone reads; only the owner changes or deletes |

## Tests

```bash
python manage.py test
```

## AI Usage

Tools: Claude (Claude Code).

Used for: project scaffolding, settings, the extended user model, base templates and partials, CSS, and tests.
Every generated file was reviewed and adapted to the Mendhub concept.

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
  view always set the item back to "waiting"; I changed it to do that only when the item has no other bookings left.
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

Examples are added here as the project develops.
