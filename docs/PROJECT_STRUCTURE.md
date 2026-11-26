# Proposed Django Project Structure

The project should remain a modular monolith. Apps correspond to ownership boundaries in the domain, while shared templates and small utilities live in `core`. Views coordinate HTTP; forms validate input; services/policies enforce business rules; models express persistence and local invariants. Avoid hiding cross-object rules in template tags or model signals.

```text
timecapsule/
├── manage.py
├── pyproject.toml                 # dependencies/tooling, added during implementation
├── .env.example                   # names/placeholders only; never secrets
├── config/
│   ├── __init__.py
│   ├── settings/
│   │   ├── base.py
│   │   ├── development.py
│   │   └── production.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
├── apps/
│   ├── core/
│   │   ├── views.py               # landing, health, safe errors
│   │   ├── middleware.py          # correlation/security helpers only
│   │   ├── time.py                # timezone/clock adapter
│   │   ├── validators.py          # common upload and text validators
│   │   ├── templates/core/
│   │   ├── static/core/css/
│   │   └── tests/
│   ├── accounts/
│   │   ├── models.py              # User, UserProfile
│   │   ├── forms.py
│   │   ├── views.py
│   │   ├── services.py            # verification/profile/account operations
│   │   ├── urls.py
│   │   ├── templates/accounts/
│   │   └── tests/
│   ├── capsules/
│   │   ├── models.py              # Capsule, CapsuleMembership
│   │   ├── forms.py
│   │   ├── views.py
│   │   ├── policies.py            # RevealEngine/action decisions
│   │   ├── services.py            # create/publish/cancel/archive
│   │   ├── queries.py             # membership-scoped query functions
│   │   ├── urls.py
│   │   ├── templates/capsules/
│   │   └── tests/
│   ├── invitations/
│   │   ├── models.py              # CapsuleInvitation
│   │   ├── forms.py
│   │   ├── views.py
│   │   ├── services.py            # token issue/accept/decline/revoke
│   │   ├── mail.py
│   │   ├── urls.py
│   │   ├── templates/invitations/
│   │   └── tests/
│   ├── memories/
│   │   ├── models.py              # Contribution, Attachment, Prediction, Reflection
│   │   ├── forms.py
│   │   ├── views.py
│   │   ├── services.py            # contribution, upload, reflection
│   │   ├── storage.py             # private storage adapter
│   │   ├── queries.py             # reveal/timeline/prediction querysets
│   │   ├── urls.py
│   │   ├── templates/memories/
│   │   └── tests/
│   └── notifications/
│       ├── models.py              # Notification and optional outbox state
│       ├── services.py            # dedupe/create/mark-read
│       ├── email_backend.py
│       ├── urls.py
│       ├── templates/notifications/
│       └── tests/
├── templates/
│   ├── base.html
│   ├── components/
│   └── registration/
├── static/
│   ├── css/tokens.css
│   ├── css/components.css
│   ├── css/layout.css
│   └── js/                         # progressive enhancement only
├── private_media/                  # development only; outside public static root
├── docs/
└── tests/                          # cross-app integration/security tests
```

## App ownership

- **`accounts`:** Use Django auth as the identity source. Other apps reference `settings.AUTH_USER_MODEL`, never import a concrete user implementation by class name outside the account app.
- **`capsules`:** Own lifecycle timestamps, memberships, policy, and capsule-facing queries. `Capsule.phase_at(now)` may be a pure helper, while authorization stays in the policy service.
- **`invitations`:** Own token hashing and invitation transition rules. Acceptance calls the capsule membership service inside one transaction; it must not duplicate membership creation logic.
- **`memories`:** Own sealed payload and private media. It asks the Reveal Engine for permission rather than defining separate reveal semantics.
- **`notifications`:** Own notification dedupe and delivery status. Domain services request notifications through this interface; email delivery is after-commit/outbox work.
- **`core`:** Keep generic helpers small. It should not import every app's models or become a domain catch-all.

## Business-logic placement

1. **Model:** field-level constraints, choices, `__str__` that exposes only safe identifying metadata, and pure calculations. Do not put email sends or cross-app orchestration in `save()` hooks.
2. **Form:** HTTP input parsing, field validation, friendly errors. Forms do not make the final authorization decision.
3. **Policy/service:** object-level authorization, database-time checks, transaction boundaries, row locking, activity event creation, and cross-model invariants. Services are the authority for writes.
4. **Query module:** membership-scoped reads, eligibility filtering, stable ordering, and `select_related`/`prefetch_related`. Query functions must avoid returning unauthorized payloads.
5. **View:** authenticate, bind form, call service/query, choose template/redirect. Keep views thin and avoid multiple subtly different time checks.
6. **Template/JavaScript:** presentation and progressive enhancement only. Never hide already-delivered unauthorized data with CSS.

## Configuration and migrations

Set `AUTH_USER_MODEL` before generating the first migration. Keep development and production settings separate, read secrets from environment/secret storage, set `USE_TZ=True`, and use PostgreSQL in integration testing. Database trigger functions for sealing belong in explicit reversible Django migrations with comments and tests. Private upload storage must be configured separately from `STATIC_ROOT`; `MEDIA_URL` should not expose protected objects publicly.

## App-size restraint

If the student project needs fewer apps, `invitations` may be merged into `capsules`, and `notifications` may start as a small module in `core`. Keep the ownership boundaries and service APIs even if code folders are merged. Do not create a separate microservice or deployable component for any domain module.
