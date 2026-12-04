# Build plan

Deadline: 7 Dec 2026, evening. One working session and one or more real commits per day.
Each session ticks off its items here and commits with a descriptive message.

## Day 1 — Fri 4 Dec: foundation
- [x] Project, 5 apps (accounts, events, repairs, skills, api), env-based settings, SQLite/Postgres via `DATABASE_URL`
- [x] Extended `User` + `Profile` (one-to-one, auto-created by signal)
- [x] Register / login / logout (CBVs), base template, nav/footer/messages/form partials, home page
- [x] Celery wiring (eager locally), README, `.env.example`, first tests

## Day 2 — Sat 5 Dec: domain models and CRUD
- [ ] `skills.Skill` (name, slug, description)
- [ ] `events.RepairCafe` (name, address, city, owner FK→User, image) and `events.RepairEvent` (cafe FK, title, starts_at, ends_at, capacity, volunteers M2M→User)
- [ ] `repairs.Item` (owner FK→User, title, description, photo, skills_needed M2M→Skill, status choices) and `repairs.Booking` (item FK, event FK, created_at, unique together) and `repairs.RepairLog` (booking one-to-one, fixer FK, outcome choices, notes)
- [ ] `Profile.skills` M2M→Skill
- [ ] Model validation (`clean()`: ends_at after starts_at, booking within capacity, event in the future), Meta ordering/constraints
- [ ] Admin registrations; data migration creating groups **Organisers** and **Fixers** with distinct permissions
- [ ] Forms (aim for 7+ total): profile edit, cafe, event, item, booking, repair log, item search/filter. Custom labels, help texts, placeholders, error messages; read-only/disabled fields in at least 2 forms
- [ ] CBV CRUD for RepairCafe, RepairEvent and Item, with owner-only edit/delete (`UserPassesTestMixin`) and delete confirmation pages
- [ ] Nav links for every new page; tests for models, validation and permissions

## Day 3 — Sun 6 Dec: pages, API, async, polish
- [ ] Remaining pages to reach 15+ (10+ dynamic): event list (filter by city/date, sort), event detail, item list/detail, my bookings, profile detail and edit, fixer directory by skill, repair log detail, impact stats page
- [ ] Custom template filter (e.g. `kg_saved`) and custom inclusion tag (e.g. upcoming events)
- [ ] Custom 404 and 500 pages
- [ ] DRF: serializers + viewsets for events and items, owner permission class, routes under `/api/`
- [ ] Celery tasks: booking confirmation email on booking, scheduled reminder for next-day events (beat schedule)
- [ ] Accessibility/UI pass: contrast, alt text, labels, keyboard focus, responsive check
- [ ] Tests up to 15+

## Day 4 — Mon 7 Dec: deploy and document (finishes 4 h before deadline)
- [ ] Production config: Postgres, `collectstatic`, gunicorn `Procfile`/start command, Redis broker
- [ ] Deploy to a cloud platform (Render/Railway); smoke test the live site
- [ ] README: deployment, project structure, sample `.env`, full AI Usage section with example prompts
- [ ] Final test run, verify every page is reachable from navigation
