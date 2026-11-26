# TimeCapsule — Project Blueprint

**Tagline:** *Write today. Discover tomorrow.*  
**Project type:** B.Tech Information Technology, full-stack web application  
**Status:** Architecture approved; MVP implementation has begun.

## Executive summary

TimeCapsule is a private memory-preservation application built around a promise: a person or group records something now and returns to it later. A capsule can hold letters, photographs, documents, structured predictions, and (after reveal) reflections. A scheduled reveal gives the experience its purpose; the application must enforce the date on every protected request rather than trust a browser countdown or a background job.

The recommended implementation is a Django modular monolith using server-rendered templates, PostgreSQL, private file storage, and a small custom CSS design system. Personal capsules and collaborative capsules share one domain model. Collaborative participants each own one private contribution; neither other participants nor the creator can inspect it before the reveal. At or after the configured UTC reveal instant, active authorized members may see the eligible contributions together.

The scope is deliberately achievable for a college project. It includes account/profile management, capsule lifecycle, invitations, sealed contributions, authorized attachments, predictions/reflections, notifications, an accessible reveal, and a chronological timeline. It does not require React, machine learning, microservices, paid APIs, or a distributed task system.

## Problem statement

Digital memories are usually stored in tools optimized for immediate access. Notes and shared drives do not create a meaningful future moment, and ordinary group folders expose contributions as soon as they are uploaded. People also lack a structured way to revisit old predictions and reflect on what changed. TimeCapsule addresses the product problem and the access-control problem together: content is intentionally deferred, and the reveal remains private to the capsule's participants.

## Proposed solution

Users create personal or collective capsules with a title, description, contribution deadline, reveal date, and optional cover image. A collective capsule is published into an accepting period. An invited person accepts using a single-use, expiring invitation, becomes a member, and submits their own contribution. Members can view and revise their own contribution until the deadline. A centralized policy checks current server time and membership for every page, download, and mutation. Before reveal, even the creator cannot read another member's contribution. After reveal, authorized active members receive a collective presentation of eligible entries, predictions, and their own private reflections.

## Objectives

1. Preserve personal and shared memories in a form tied to a meaningful future date.
2. Prove object-level authorization for capsule pages, contributions, and downloads.
3. Keep collaborative submissions private from all other members until one common reveal time.
4. Model capsule progress without inconsistent duplicated status flags.
5. Connect an original prediction with a later outcome and reflection.
6. Deliver a polished, responsive, keyboard-accessible experience using Django templates.
7. Keep implementation, hosting, and operation realistic for one student or a small student team.

## Target users

- **Individual memory keeper:** writes a future letter, saves a photograph, and returns after a milestone.
- **Group organizer / creator:** sets dates and identity, invites a known group, and manages capsule metadata without reading sealed content.
- **Participant:** accepts an invitation and contributes privately before the deadline.
- **Returning member:** opens a revealed capsule, compares predictions with outcomes, and writes reflections.
- **Administrator:** handles accounts and operational metadata while minimizing access to private content.

The MVP assumes adults or users able to consent to private data storage. A public discovery feed, anonymous public capsules, and minors' accounts are out of scope.

## Functional scope

### Essential MVP

- Registration, login/logout, password reset, email verification, profile timezone and basic settings.
- Personal and collaborative private capsules; save a draft, publish, set a deadline and reveal time, edit allowed metadata, or cancel before sealing.
- Membership and invitation workflows with expiring, single-use token links.
- One contribution per membership, with private text, optional group message, structured predictions, and validated attachments.
- Derived `draft`, `accepting`, `sealed`, and `revealed` phases; explicit cancellation; archive state per member.
- A single server-side Reveal Engine/policy for all access checks, including direct attachment requests.
- Collective reveal for eligible participants, including a meaningful opening screen and chronological contributions.
- Post-reveal predictions and private reflections; a personal chronological timeline.
- In-app notifications and a minimal email backend for verification, invitation, and reminder messages.
- Staff-only operational screens that do not expose sealed contribution bodies or attachment content.
- Responsive, accessible templates and a custom CSS token system.

### Optional / later enhancements

- Scheduled email reminders and reveal notices through Celery/Redis, only if a measured need justifies the extra services.
- Analytics charts (for example, prediction outcomes over time) using Chart.js.
- Group-shared reflections, export bundles, additional media types, configurable capsule themes, and calendar integrations.
- Object storage and CDN delivery, once deployment scale requires it; private authorization must remain in Django.
- Web push, passkeys, accessibility personalization, and an audit dashboard.

No optional feature is required to demonstrate the product's core promise. AI prediction, public social networking, real-time collaboration, and end-to-end encryption are not MVP goals.

## Core modules

| Module | Responsibility |
|---|---|
| `accounts` | Custom Django user, profile, registration, verification, account recovery, preferences. |
| `capsules` | Capsule metadata, membership, lifecycle policy, creator controls, reveal orchestration. |
| `invitations` | Token lifecycle, invite acceptance/decline/revoke, expiry, email dispatch. |
| `memories` | Contributions, attachments, predictions, reflections, timeline queries. |
| `notifications` | In-app notification records, deduplication, email delivery adapters. |
| `core` | Shared templates, health/error pages, time utilities, access-denied behavior and design primitives. |

The module split is conceptual and may map to fewer Django apps if the implementation team needs a smaller footprint. See [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md).

## Lifecycle and access summary

`Capsule.phase` is calculated, not independently edited: `draft` when `published_at` is null; `accepting` when published and `now < contribution_deadline`; `sealed` when `contribution_deadline <= now < unlock_at`; `revealed` when `now >= unlock_at`. A cancelled capsule is a separate explicit terminal condition. `archived_at` belongs to a membership, because one member can archive a revealed capsule while another keeps it active. All comparisons use aware UTC instants, with equality belonging to the later phase: the exact deadline is sealed; the exact unlock instant is revealed.

The server checks the phase on each request. A scheduler may send reminders or pre-create notifications, but does not grant access. Before reveal, a member can read and edit only their own contribution, only until sealing; the creator can manage capsule settings and invitations but cannot read another person's payload. After reveal, an active member can read all eligible contributions. A removed or withdrawn member loses access to the collection. File downloads pass through the same policy as the associated capsule.

## Non-functional requirements

- **Security/privacy:** deny by default, authenticate protected views, scope every object query to membership, protect every file request, and never send private payload fields before authorization.
- **Integrity:** database foreign keys and uniqueness constraints protect ownership; atomic services and row locks protect concurrent deadline operations; PostgreSQL triggers are recommended to reject late direct mutations of sealed payload rows.
- **Time correctness:** store aware UTC timestamps with Django `USE_TZ=True`; use the configured database/server clock for decisions; format dates in the member's selected IANA timezone.
- **Maintainability:** modular monolith, explicit service/policy layer, thin views/forms, documented invariants, and focused tests.
- **Usability/accessibility:** keyboard support, semantic HTML, visible focus, sufficient contrast, reduced-motion support, clear errors, and responsive layouts.
- **Performance:** paginate lists/timelines, prefetch related data, constrain upload size/types, and avoid querying all memories for a dashboard.
- **Availability:** single-instance deployment is acceptable for MVP; database backups and recoverable private media are required before real users rely on it.
- **Scalability:** one Django/PostgreSQL deployment supports the expected academic demonstration; isolate storage and mail adapters so services can change later.

## Technical feasibility

Django supplies mature authentication, forms, CSRF defense, ORM transactions, template rendering, and an admin framework. PostgreSQL supplies relational integrity, partial indexes, JSONB for limited event metadata, row-level transactional locking, and trigger support. A small app team can implement the reveal policy and tests without operating distributed infrastructure. Private local media is sufficient for development; production must use storage outside the public static path and serve files only after authorization.

The most technically demanding work is not the countdown animation. It is ensuring every access path uses identical authorization, preventing a creator from bypassing contribution privacy, handling requests that race the deadline, and aligning private attachment storage with database access.

## Limitations and project risks

- Time-based access is an application authorization rule, not cryptographic time-lock encryption. Database operators and infrastructure administrators may have privileged access; the application does not promise that ciphertext is unknowable to them.
- A participant who has already seen or copied content after reveal cannot be made to forget it. Revoking membership prevents future application access only.
- Email delivery may be delayed or rejected. Email is an invitation/notification channel, never the authority for membership or reveal.
- Local file storage is not durable or horizontally scalable by itself; deployments need backups and a private storage plan.
- Browser animations and background notifications improve presentation but do not establish eligibility.
- No legal retention, jurisdiction, or privacy regime has yet been selected; deployment outside a classroom requires a policy review and operational retention decisions.

## Assumptions and unresolved choices

1. Capsules are private and have no public share links in the MVP.
2. A collaborative capsule begins accepting contributions when published; invitations are sent only while it is accepting.
3. Both deadlines are mandatory and `published_at < contribution_deadline < unlock_at`.
4. A member may have one aggregate contribution per capsule membership; it may include multiple attachments and predictions.
5. Contributions and attachments submitted before the deadline become immutable at the deadline. A PostgreSQL trigger is the recommended defense against accidental ORM/direct SQL writes.
6. The creator is also a member, but has no sealed-content privilege over another member.
7. Reflections are private to their author in MVP. Group sharing is a future opt-in design decision.
8. Leaving before the deadline excludes that member's contribution from reveal; leaving after sealing cannot alter the sealed record but revokes that user's later access. Retention/deletion policy needs product approval before a public launch.
9. Email verification is required before capsule creation and invitation acceptance. Invitation delivery to an address already belonging to a user still requires authenticated account confirmation.
10. PostgreSQL is the authoritative relational database and decision clock. All application instances must use synchronized clocks, but policy compares with database time where transaction-boundary races matter.

## Future enhancements

After the MVP is stable, the team may add optional shared reflections, richer media processing, downloadable personal archives, Celery-backed reminders, analytics, accessibility options, encrypted backups, and object storage. Any expansion must preserve membership scoping and server-side reveal checks. No AI claim about actual future outcomes is planned; predictions are structured prompts for reflection.

## Architecture review summary

1. **Recommended architecture:** Django modular monolith, server-rendered templates, PostgreSQL, private media, one centralized Reveal Engine, and in-app/email notifications.
2. **Database entities:** `User`, `UserProfile`, `Capsule`, `CapsuleMembership`, `CapsuleInvitation`, `CapsuleContribution`, `CapsuleAttachment`, `Prediction`, `Reflection`, `Notification`, and `ActivityLog`.
3. **Hardest engineering challenges:** object-level access control; collective privacy; deadline race handling; private attachment delivery; lifecycle correctness; user-data retention.
4. **Differentiators:** collective reveal with sealed member contributions; cinematic but accessible reveal; structured prediction-to-reflection links; memory timeline.
5. **MVP:** private personal/group capsules, invitations, contribution sealing, protected files, reveal, predictions/reflections, timeline, and core notifications.
6. **Optional enhancements:** scheduled task infrastructure, charts, shared reflections, richer storage/export, web push.
7. **Decisions implemented:** email is the account identifier; verification is required before capsule creation and invitation acceptance; reflections are private to their author; leaving behavior follows assumption 8. Account deletion and retention semantics remain open and need a product decision before public deployment.
