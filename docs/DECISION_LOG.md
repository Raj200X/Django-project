# Architecture Decision Log

This log captures the approved MVP baseline and remaining production decisions. Entries marked **Open** still need product input before public deployment.

## ADR-001 — Use a modular monolith

- **Status:** Approved for MVP.
- **Decision:** One Django application with domain modules/apps for accounts, capsules, invitations, memories, notifications, and core.
- **Reason:** The project needs clear boundaries but not network deployment complexity. One transaction can atomically accept an invitation or save a contribution and related rows.
- **Trade-off:** A single application process scales less independently than services, but is easier to build, test, and deploy for a college project.

## ADR-002 — Use server-rendered Django templates for MVP

- **Status:** Approved for MVP.
- **Decision:** Django views/forms/templates and progressive enhancement with HTML/CSS/JavaScript.
- **Reason:** Keeps the stack aligned with course goals and lets authorization remain close to server-side rendering. No REST API or React dependency is needed for the required experience.
- **Trade-off:** Rich client interactions are more limited; add narrowly scoped JSON only when a concrete UX need appears.

## ADR-003 — Use PostgreSQL as source of truth

- **Status:** Approved for MVP.
- **Decision:** PostgreSQL stores identity references, memberships, lifecycle timestamps, payload metadata, and notification state.
- **Reason:** It provides relational constraints, transactions, row locks, partial indexes, and trigger support for deadline integrity.
- **Trade-off:** PostgreSQL-specific trigger/locking behavior needs PostgreSQL integration tests; SQLite alone cannot validate it.

## ADR-004 — Establish a custom email-based user before the first migration

- **Status:** Approved for MVP.
- **Decision:** Custom Django user with normalized unique email as `USERNAME_FIELD` and the unused username field removed/disabled consistently; Django password/session machinery remains authoritative.
- **Reason:** Invitations are email-addressed and using email as login avoids a separate username concept.
- **Trade-off:** The model must be configured before initial migrations; this is difficult to change later. Verification is required before capsule creation and invitation acceptance.

## ADR-005 — Derive capsule phase from timestamps; store only explicit terminal events

- **Status:** Approved for MVP.
- **Decision:** Derive draft/accepting/sealed/revealed from `published_at`, contribution deadline, unlock time, and current time. Store cancellation timestamp. Store archive time on each membership.
- **Reason:** Avoids contradictory `status`, `is_locked`, `is_sealed`, and `is_revealed` columns. Archive is personal, not global.
- **Trade-off:** Phase must be calculated at read time and a reminder job cannot be treated as the source of truth.

## ADR-006 — Centralize authorization in the Reveal Engine

- **Status:** Approved for MVP.
- **Decision:** All capsule content, mutation, prediction/reflection, and attachment decisions call one policy service with an explicit action.
- **Reason:** Prevents page views and download views from implementing slightly different access rules.
- **Trade-off:** The service becomes security-critical; changes require policy tests and direct-route tests.

## ADR-007 — Check the authoritative clock on every protected request

- **Status:** Approved for MVP.
- **Decision:** Use aware UTC values and database time at sensitive transaction boundaries; a scheduler can notify but cannot grant reveal access.
- **Reason:** A delayed/missed worker or altered browser clock must not affect access.
- **Trade-off:** Database-time injection and boundary tests need care; clocks across deployed hosts still require operational synchronization.

## ADR-008 — Keep one contribution per membership and separate immutable predictions from reflections

- **Status:** Approved for MVP.
- **Decision:** One aggregate contribution per capsule membership owns private text, attachments, and predictions. Post-reveal reflection is separate and may reference one prediction.
- **Reason:** Ownership is unambiguous and the original prediction remains intact for comparison.
- **Trade-off:** Multiple submissions/versions are not represented in MVP; add explicit versioning only if required.

## ADR-009 — Use application checks plus PostgreSQL trigger protection for sealing

- **Status:** Approved for MVP.
- **Decision:** Contribution services lock capsule rows and check database time; triggers reject ordinary late insert/update/delete of contribution, prediction, and attachment metadata.
- **Reason:** Service checks provide useful errors; triggers backstop accidental direct ORM/queryset writes.
- **Trade-off:** Triggers add migration and testing complexity and require an explicit privileged purge path. This is justified because sealing is a core product invariant.

## ADR-010 — Use private media and policy-checked downloads

- **Status:** Approved for MVP.
- **Decision:** Store uploads outside public static paths under random opaque keys; Django streams after membership/reveal authorization.
- **Reason:** Hiding links or using random names does not prevent a direct URL from bypassing access controls.
- **Trade-off:** Streaming can consume web worker capacity; production can move bytes to private object storage after authorization is established.

## ADR-011 — A collective reveal is a query, not a batch state transition

- **Status:** Approved for MVP.
- **Decision:** At or after unlock, one authorized query returns all eligible contributions based on immutable membership/submission times.
- **Reason:** Avoids partially revealing a capsule while a scheduler updates one entry at a time.
- **Trade-off:** Larger capsules require pagination or staged rendering, but every page still has the same authorization boundary.

## ADR-012 — Keep MVP reflections private and use in-app notifications first

- **Status:** Approved for MVP.
- **Decision:** Reflections are private to their author; notifications are database-backed and email delivery is secondary. Celery/Redis is optional.
- **Reason:** Limits privacy ambiguity and infrastructure while satisfying the reflection and reminder experience.
- **Trade-off:** Group reflection exchange and high-volume scheduled reminders are deferred.

## ADR-013 — Keep user-facing role access distinct from staff operations

- **Status:** Approved for MVP.
- **Decision:** Staff can manage operational account metadata but cannot read content through ordinary admin views or product routes.
- **Reason:** Creator and participant privacy expectations should not disappear because of a broad staff flag.
- **Trade-off:** Support troubleshooting may require content-independent diagnostics and an explicitly governed break-glass process.

## ADR-014 — Treat timezone as presentation preference, not stored event semantics

- **Status:** Approved for MVP.
- **Decision:** Persist UTC instants; store IANA timezone on profile and capsule for clear display; display dates in the chosen zone.
- **Reason:** A global event should have one instant even when participants live in different zones or DST changes.
- **Trade-off:** Ambiguous local-time input needs explicit validation/confirmation.

## Open product decisions

| ID | Decision needed | Current assumption | Consequence if changed |
|---|---|---|---|
| O-01 | What happens to a member's sealed contribution if they withdraw after the deadline? | Implemented assumption: they lose access, but the frozen contribution remains visible to remaining active members. | Changing this may require redaction/versioning, group-consent rules, and different eligibility snapshots. |
| O-02 | Is email verification mandatory for every account or only invitation acceptance? | Implemented: verification is required before capsule creation and invitation acceptance. | Relaxing this changes account and mail flows. |
| O-03 | Confirm email as login ID. | Implemented: normalized email is the login ID. | Changing it requires account model and invitation matching changes. |
| O-04 | May members share reflections with the group? | Implemented MVP assumption: reflections are private. | Shared reflections need visibility controls, edits/audit policy, and new authorization tests. |
| O-05 | What is the retention/account deletion policy? | Do not cascade-delete collaborative history; resolve before public launch. | Governs anonymization, attachment purge, backups, and legal compliance. |
| O-06 | Can creator change unlock time after participants submit? | Implemented: schedule can change before any contribution is submitted; submissions lock schedule fields. | If allowed later, consent and notification rules must be defined. |
| O-07 | What file types, sizes, and scanner are available? | Implemented: JPG, PNG, GIF, WebP, and PDF up to 10 MB; signature validation only, no antivirus scanner. | A scanner and alternate limits can be added after deployment needs are known. |

## Change procedure

When a decision changes, update this log, the blueprint, requirements, database, relevant diagrams/routes, traceability, and tests together. Do not amend only one document and leave conflicting behavior elsewhere.
