# Build plan

Deadline: 7 Dec 2026, evening. One working session and one or more real commits per day.
Each session ticks off its items here and commits with a descriptive message.

## Day 1 — Fri 4 Dec: foundation
- [x] Project, 5 apps (accounts, events, repairs, skills, api), env-based settings, SQLite/Postgres via `DATABASE_URL`
- [x] Extended `User` + `Profile` (one-to-one, auto-created by signal)
- [x] Register / login / logout (CBVs), base template, nav/footer/messages/form partials, home page
- [x] Celery wiring (eager locally), README, `.env.example`, first tests

## Day 2 — Sat 5 Dec: domain models and CRUD
- [x] `skills.Skill` (name, slug, description)
- [x] `events.RepairCafe` (name, address, city, owner FK→User, image) and `events.RepairEvent` (cafe FK, title, starts_at, ends_at, capacity, volunteers M2M→User)
- [x] `repairs.Item` (owner FK→User, title, description, photo, skills_needed M2M→Skill, status choices) and `repairs.Booking` (item FK, event FK, created_at, unique together) and `repairs.RepairLog` (booking one-to-one, fixer FK, outcome choices, notes)
- [x] `Profile.skills` M2M→Skill
- [x] Model validation (`clean()`: ends_at after starts_at, booking within capacity, event in the future), Meta ordering/constraints
- [x] Admin registrations; data migration creating groups **Organisers** and **Fixers** with distinct permissions
- [x] Forms (aim for 7+ total): profile edit, cafe, event, item, booking, repair log, item search/filter. Custom labels, help texts, placeholders, error messages; read-only/disabled fields in at least 2 forms
- [x] CBV CRUD for RepairCafe, RepairEvent and Item, with owner-only edit/delete (`UserPassesTestMixin`) and delete confirmation pages
- [x] Nav links for every new page; tests for models, validation and permissions

Done on Day 2 beyond the list: role choice at sign-up (visitor / fixer / organiser → group), `Item.weight_kg` for impact stats,
basic list + detail pages for cafés, events and items (Day 3 adds filtering, sorting and the rest), 17 tests.

## Day 3 — Sun 6 Dec: pages, API, async, polish
- [ ] Views for the forms that already exist: booking create (`BookingForm`), repair log create (`RepairLogForm`, pass the booking as `initial`), profile edit (`ProfileForm`)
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
