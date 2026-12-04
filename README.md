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

## Tests

```bash
python manage.py test
```

## AI Usage

Tools: Claude (Claude Code).

Used for: project scaffolding, settings, the extended user model, base templates and partials, CSS, and tests.
Every generated file was reviewed and adapted to the Mendhub concept.

Example prompts and refinements are added here as the project develops.
