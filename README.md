# TimeCapsule

**Write today. Discover tomorrow.**

TimeCapsule is a Django application for personal and collaborative digital time capsules. Members preserve letters, predictions, photos, and documents for a future reveal. In collaborative capsules, each member's contribution remains private from the other members and creator until the reveal time.

## Current implementation

The repository contains the architecture blueprint in [`docs/`](docs/README.md) and a server-rendered Django MVP with:

- Email-based accounts, signed email verification, profile timezone settings, password reset, and password changes.
- Personal and collaborative capsules, membership, derived lifecycle phases, publish/cancel/archive actions.
- Single-use expiring invitations with hashed token storage and verified-email acceptance.
- Member-owned contribution workbench, structured predictions, private image/PDF attachments, and post-reveal reflections.
- A shared server-side reveal policy for capsule pages, contribution access, and file downloads.
- In-app notifications, a personal memory timeline, and metadata-only staff/admin views.
- Custom responsive CSS and a reduced-motion-aware countdown/reveal transition.

This is a college-project implementation. It does not claim cryptographic time-lock encryption, end-to-end encryption, malware scanning, or a production data-retention regime.

## Local setup

Python 3.11 or newer is recommended. A local SQLite database is used if PostgreSQL environment variables are not set. For PostgreSQL, set `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, and `POSTGRES_PORT` before migrating.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

The example file documents environment variable names; export the values in your shell or load them with your preferred local environment tool. The development email backend prints verification, password-reset, and invitation emails to the terminal.

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open `http://127.0.0.1:8000/`. Register an account, then copy the verification link from the development server output. Create and publish a capsule, or use a second verified account to accept a collaborative invitation.

## Database and private files

PostgreSQL is the recommended database. Migration `memories.0002_seal_payloads` installs PostgreSQL triggers that reject inserts, updates, and deletes to contribution, prediction, and attachment metadata after the deadline. SQLite remains useful for local exploration, but does not install these trigger guards; service-level checks still apply. Use PostgreSQL when evaluating the database-level sealing guarantee.

Uploaded files are stored under `private_media/`, which is excluded from version control and is not served through `MEDIA_URL` or Django's static-file handler. Downloads pass through an authenticated view that applies capsule membership and reveal policy. Back up private media alongside the database if you keep any user data.

## Project layout

- `config/` — Django settings and root URL configuration.
- `apps/accounts/` — custom user, profile, authentication, verification.
- `apps/capsules/` — capsule, membership, lifecycle policy and services.
- `apps/invitations/` — invitation token and acceptance flow.
- `apps/memories/` — contributions, attachments, predictions, reflections.
- `apps/notifications/` — in-app notification state.
- `apps/core/` — shared pages, timezone/database clock helpers, activity events.
- `templates/` and `static/` — server-rendered UI and design system.
- `docs/` — full architecture and implementation documentation.

## Important security notes

- UUIDs do not grant access. Protected pages and downloads verify membership and the server-side reveal time.
- The browser countdown is presentation only; refresh to get the server's current reveal decision.
- The creator can manage metadata and invitations but cannot inspect another member's sealed contribution.
- Local uploads are type/signature checked and downloaded as attachments. No antivirus scanner is bundled.
- Before public deployment, configure a strong `SECRET_KEY`, `DEBUG=False`, HTTPS, PostgreSQL, private durable storage, mail delivery, backups, rate limits, and an approved privacy/retention policy.

## Architecture reference

Start with [`docs/README.md`](docs/README.md). The [Security and Privacy Design](docs/SECURITY_AND_PRIVACY.md), [Database Design](docs/DATABASE_DESIGN.md), [Route Design](docs/API_AND_ROUTE_DESIGN.md), and [Testing Strategy](docs/TESTING_STRATEGY.md) describe the intended guarantees and known operational limits.
