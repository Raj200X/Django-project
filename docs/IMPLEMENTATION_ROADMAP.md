# Implementation Roadmap

The plan is staged so that each phase produces a demonstrable increment. Core access control is implemented before collaborative content is populated. The six phases below match the MVP; optional enhancements are isolated to Phase 6 or later.

## Phase 1 — Project Foundation (**Essential MVP**)

**Deliverables:** Django project, custom email-based user model before first migration, PostgreSQL settings, secure environment configuration, account/profile flows, base templates, design tokens, reusable form/button/card primitives, app skeleton and CI-ready test configuration.

**Dependencies:** Approved account identifier, supported Python/Django/PostgreSQL versions, local development configuration.

**Django apps:** `core`, `accounts`.

**Database changes:** User, UserProfile, Django auth/session tables. Set `AUTH_USER_MODEL` before any migration.

**Testing requirements:** Registration/login/logout, email normalization, password reset/verification, profile timezone validation, base accessibility and CSRF checks.

**Definition of done:** A user can register, verify, sign in, set timezone, and see a responsive authenticated shell; no capsule app logic exists yet; secrets are not committed.

## Phase 2 — Capsule Management (**Essential MVP**)

**Deliverables:** Personal/collective capsule drafts, creator membership, publication, dates and validation, member-scoped dashboard/list/detail, per-user archive fields, cancellation before sealing, lifecycle resolver.

**Dependencies:** Phase 1 and resolved lifecycle/date policy.

**Django apps:** `capsules`, with shared shell in `core`.

**Database changes:** Capsule, CapsuleMembership, ActivityLog base event types and indexes/constraints.

**Testing requirements:** Phase boundary unit tests, creator membership atomicity, invalid date order, per-member archive isolation, cancellation transitions, object-scope tests.

**Definition of done:** Draft/accepting states derive correctly; invalid transitions fail; no duplicated phase flag exists; creator can view only their capsule.

## Phase 3 — Time-Based Access and Private Memories (**Essential MVP**)

**Deliverables:** Central Reveal Engine, contribution form/workbench, predictions, private media storage adapter, validated uploads, protected download endpoint, database sealing triggers, locked/countdown and reveal screens for personal capsules.

**Dependencies:** Phase 2; PostgreSQL available for trigger and row-lock work; file storage path and limits decided.

**Django apps:** `capsules`, `memories`.

**Database changes:** CapsuleContribution, CapsuleAttachment, Prediction; trigger functions and supporting indexes.

**Testing requirements:** Author-only access, exact deadline/unlock comparisons, stale POST, direct ID/URL denial, trigger enforcement, upload validation, file authorization and transaction compensation.

**Definition of done:** No browser clock or task controls access; every protected content/file read consults the same policy; one user can create, seal, and reveal a personal capsule.

## Phase 4 — Collaborative Capsules (**Essential MVP**)

**Deliverables:** Invitation issue/preview/accept/decline/revoke, verified-email matching, membership lifecycle, multiple private contributions, collective eligibility query and reveal ordering, collaboration-specific UX.

**Dependencies:** Phase 3 policy and storage; invitation token security decision.

**Django apps:** `invitations`, `capsules`, `memories`.

**Database changes:** CapsuleInvitation, additional membership constraints and event types; uniqueness/dedupe indexes.

**Testing requirements:** Single-use invite race, expired/wrong-email acceptance, creator isolation, participant isolation, withdrawal before/after seal, collective release consistency.

**Definition of done:** Several users can contribute; no one can inspect another sealed entry; at one derived instant all eligible entries appear to active members together.

## Phase 5 — Predictions, Reflections, Timeline (**Essential MVP**)

**Deliverables:** Private post-reveal reflections linked to original predictions, outcome labels, paginated chronological timeline, dashboard “next reveal” and recent-memory views.

**Dependencies:** Revealed contribution query and membership-aware timeline data.

**Django apps:** `memories`, `capsules`.

**Database changes:** Reflection, timeline indexes; optionally refine activity event allowlist.

**Testing requirements:** Same-member/same-capsule linkage, pre-reveal denial, original prediction immutability, timeline ordering/pagination/privacy, empty states.

**Definition of done:** User can compare a preserved prediction with a later outcome and reflect without modifying the sealed original.

## Phase 6 — Notifications, Polish, and Release (**Core MVP + optional enhancements**) 

**Deliverables:** In-app notifications with dedupe, email verification/invitation and optionally reminders, admin-safe operational views, responsive/accessibility polish, deployment and backup docs, final security review.

**Dependencies:** Stable domain event types and tested access policy.

**Django apps:** `notifications`, `core`, all UI apps.

**Database changes:** Notification and final activity indexes; no denormalized reveal status.

**Testing requirements:** Dedupe/retry/failure behavior, email privacy, staff data exposure, responsive screen and keyboard/reduced-motion review, PostgreSQL integration suite.

**Definition of done:** Required screens/states are complete; core security test matrix passes; backup/restore for DB and private files is documented. **Optional:** Celery/Redis reminders only after a measured need; Chart.js analytics only after useful data and privacy review.

## Suggested milestone plan

For a small student team, target 1–2 weeks per phase depending on course schedule. Keep Phase 3 and 4 as the largest risk areas. Build and review a testable slice at the end of each phase; do not postpone authorization tests until visual polish is complete.

## Dependencies and release gates

Before Phase 1: settle email login and verification expectations. Before Phase 3: decide file allowlist, maximum size, and whether a malware scanner is available. Before Phase 4: approve withdrawal/retention behavior. Before any public release: choose privacy notice, retention period, backup ownership, and account-deletion policy. These are documented unresolved decisions, not reasons to broaden the MVP infrastructure.

## Future, outside MVP

Optional work after a stable release includes shared reflections, export, object storage, charts, Celery/Redis reminders, push notifications, and richer media. Each requires a new threat/privacy review and traceability update. Do not introduce React, Kubernetes, microservices, or AI as a substitute for these domain requirements.
