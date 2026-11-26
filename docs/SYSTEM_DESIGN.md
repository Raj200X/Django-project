# System Design

## 1. Recommended architecture

TimeCapsule is a modular monolith. One Django deployment owns authentication, domain rules, HTML pages, protected file responses, and notification orchestration. PostgreSQL is the authoritative store for relationships, deadlines, membership, and notification state. Media files live in private storage outside Django's public static directory. Email is an external delivery boundary; it cannot grant access.

```mermaid
flowchart LR
    browser[User browser]
    subgraph app["Django modular monolith"]
        middleware[Middleware: session, CSRF, security]
        urls[URL dispatcher]
        views[Thin views and forms]
        policy[Reveal Engine and authorization policies]
        services[Domain services: capsules, invitations, memories]
        templates[Django templates and static design system]
        notifications[Notification and email adapter]
    end
    db[(PostgreSQL)]
    files[(Private media storage)]
    mail[SMTP or Django email backend]
    browser --> middleware --> urls --> views
    views --> policy
    views --> services
    policy --> db
    services --> db
    services --> files
    views --> templates --> browser
    services --> notifications --> db
    notifications --> mail
```

**Reading the diagram:** requests enter Django's middleware and URL dispatcher. Views bind and validate forms, then call a service or policy. Domain services perform transactional writes and storage coordination; the Reveal Engine makes the shared availability decision. Templates receive only authorized data. PostgreSQL stores relational state, private storage holds opaque file objects, and email sends notifications without changing the source of truth.

## 2. Module responsibilities

| Module | Owns | Must not own |
|---|---|---|
| `accounts` | Custom `User`, `UserProfile`, authentication forms/views, verification and recovery. | Capsule access rules or contribution content. |
| `capsules` | Capsule and membership models, publication, metadata updates, lifecycle calculation, archive controls, membership-scoped queries. | Rendering private contribution payloads before policy approval. |
| `invitations` | Invitation token creation/verification, transitions, membership acceptance transaction, mail request. | Directly granting content access from possession of a token. |
| `memories` | Contributions, attachment metadata, predictions, reflections, timeline projection. | Duplicating capsule access rules. |
| `notifications` | In-app records, deduplication, message templates and email delivery adapter. | Treating email success as state transition success. |
| `core` | Shared base templates, error handling, UTC/timezone helpers, health check, common upload validators. | Becoming a catch-all for domain logic. |

## 3. Frontend/backend communication

The MVP uses ordinary Django GET/POST flows and server-rendered templates. Forms include CSRF tokens and use Post/Redirect/Get after successful writes. The browser may run a small progressive-enhancement script for a live countdown, reveal transition, and reduced-motion-aware decorative effects. It receives only public/authorized data. It never decides whether a capsule is revealed, whether a member is eligible, or whether a file can be downloaded.

`fetch`/JSON endpoints are not necessary for MVP. If later introduced for a countdown or timeline, they must use the same authorization policy and return the same minimum data as server-rendered views. No template should receive another participant's contribution object before reveal and rely on CSS/JavaScript to hide it.

## 4. Django request-response lifecycle

1. Browser sends an HTTPS request; reverse proxy applies TLS and size limits.
2. Django security/session/CSRF/authentication middleware processes it.
3. URL resolver chooses an app route; route names do not imply authorization.
4. View authenticates the user and obtains a membership-scoped object. For a protected payload, it invokes Reveal Engine before querying child data.
5. A form validates shape and user input. Domain service rechecks authorization and server time; writes occur in `transaction.atomic()` and lock the capsule row where a boundary race matters.
6. Service records an allowlisted `ActivityLog` event and deduplicated notification intent in the same database transaction where feasible.
7. View renders a template with only permitted values, or redirects after a successful mutation. Protected file reads stream from private storage after policy approval.
8. Errors return safe 404/403/validation responses. They do not disclose whether a guessed capsule ID or attachment key exists to an outsider.

For emails, persist a notification/outbox record in the transaction, then deliver after commit. This avoids sending an invite for a transaction that later rolls back. If delivery fails, retry/report it; the invitation remains pending and can be resent using a new token according to policy.

## 5. Authentication and authorization flow

Authentication uses a custom user model configured before the first migration. Email is normalized and unique; Django's configured password hasher stores password hashes. Django sessions are secure, HTTP-only, same-site cookies over HTTPS in deployment. Password reset, verification, login throttling, and session invalidation follow Django primitives plus a modest rate limit on sensitive actions.

Authorization is object-level and deny-by-default:

1. Authenticate the user.
2. Resolve a capsule only through a queryset scoped to an active membership (or the creator's permitted management relationship). For invitation acceptance, resolve by a verified token and invited email instead.
3. Ask the policy for the exact operation: view metadata, view own contribution, edit own contribution, view collective reveal, or download attachment.
4. Only then fetch or serialize protected content. Do not fetch payload and merely omit its template field.
5. Apply the same check to POST, nested IDs, attachment, prediction, and reflection routes. Staff status is not a bypass.

The service checks the policy again before writes because a request can cross a deadline between rendering and submission.

## 6. Core flows

### Capsule creation and publication

The authenticated creator submits capsule type, identity, and dates. `CapsuleService` validates strict ordering and stores a draft. A creator membership is inserted in the same transaction. On publish, the service locks the capsule, reads database time, validates the deadline is still in the future and later than publication time, sets `published_at`, and emits one publication event. Phase is computed on request; no scheduler must flip a phase column.

### Invitation creation and acceptance

While accepting, the creator submits an email. `InvitationService` normalizes the address, enforces pending-invite uniqueness/caps, generates a cryptographically random raw token, stores only its one-way digest, expiry, inviter, and target address, then queues email after commit. On accept, the user must be authenticated with verified matching email. A transaction locks/checks invitation and capsule, checks token digest, expiry, and accepting phase, creates the unique membership, marks invitation accepted, and records activity. Single-use and uniqueness constraints make duplicate requests idempotent or reject safely.

### Contribution submission and deadline sealing

The participant's POST passes membership and ownership checks. The service locks the capsule, uses PostgreSQL `clock_timestamp()` (or a consistent database-time query at the start of the locked operation), and rejects `now >= contribution_deadline`. It validates and saves contribution, predictions, attachment metadata, and upload references atomically. Private file storage writes need compensation if the database transaction fails (delete newly written objects). From the boundary onward, PostgreSQL triggers on contribution/prediction/attachment payload tables reject insert, update, and delete where DB current time has reached the parent capsule deadline. Application policy remains the primary user-facing enforcement; the trigger is defense against bypasses and coding mistakes. A separate audited retention purge uses a restricted operational path. Trigger behavior must be covered by database integration tests.

No scheduled task is required to “seal” rows. Sealing is a derived condition, and eligibility is based on immutable submission/membership timestamps. The trigger prevents edits after the deadline even if a stale form or direct ORM call is used.

### Unlock and collective reveal

On GET, Reveal Engine checks `now >= unlock_at`, cancellation, active membership, and phase. Only after the decision passes does the view query eligible contributions. Eligibility is deterministic: membership joined no later than the deadline, not withdrawn before/equal to the deadline, and contribution submitted no later than the deadline. The reveal query returns all qualifying payloads in a consistent order and excludes drafts. Every request computes the same collective set, so concurrent visitors cannot reveal only a partial subset due to sequential publication. No mass row update is required at unlock. Optional background processing may create notification records but does not grant access.

### Attachment upload and retrieval

Upload form verifies configured byte limit, extension allowlist, detected MIME and basic file signature, then stores under a random opaque key in private storage. Original filename is separately sanitized for download disposition and not used as a path. A download route takes an attachment ID, authenticates, resolves its contribution and capsule, applies the same Reveal Engine rules (before reveal, own attachment only; after reveal, eligible group attachment), and streams the file with safe content-disposition/nosniff headers. Storage bucket/web server must not expose a public URL. Image derivatives, if generated, remain private and are served under the same policy.

### Prediction and reflection

Predictions are immutable part of the sealed contribution. After reveal, the author creates a separate `Reflection` referencing a prediction or capsule membership, with outcome and notes. A service checks that both objects belong to the same capsule and member, and that reveal is available. MVP reflections are private to their author. Timeline projections combine capsule lifecycle milestones, the user's contribution timestamps, reveal date, and their reflections without copying payload text into activity records.

### Notification delivery

The application writes an in-app notification with a stable deduplication key. For mail, it records a delivery intent in the transaction and sends after commit (or a later outbox poll); failed delivery does not roll back the domain event. Basic MVP may send synchronously after commit with retry visibility. Celery/Redis is optional and should be adopted only if reminder volume or reliability requirements justify operating it.

## 7. Central Reveal Engine design

The Reveal Engine is a small domain service/policy, not an external service. It accepts a capsule, user, action, and authoritative `now` value and returns an allow/deny decision plus a reason suitable for safe logging. All views and service mutations call the same rules. Keep action checks explicit (`view_own_contribution`, `edit_own_contribution`, `view_reveal`, `download_attachment`, `manage_metadata`, `invite_member`) rather than a broad `can_access_capsule` boolean.

The phase resolver uses explicit UTC instants:

```text
if cancelled_at is not null: cancelled
elif published_at is null: draft
elif now < contribution_deadline: accepting
elif now < unlock_at: sealed
else: revealed
```

The `cancelled` test is a separate terminal gate; it is shown first in the pseudocode. The application must also reject malformed records whose dates violate ordering. The Reveal Engine has no browser dependency and no scheduler dependency.

## 8. Unique technical mechanisms

| Mechanism | Problem solved and data | Rule / complexity | Verification |
|---|---|---|---|
| Reveal Engine | Divergent view/download authorization; capsule dates and membership. | One policy evaluates action, active membership, cancellation, and DB/server time. Low to medium complexity. | Table-driven permission tests and direct URL tests. |
| Contribution sealing | Late edits or stale forms; contributions, predictions, attachment rows. | Service row lock + DB-time check, then DB trigger rejects late update/delete. Moderate PostgreSQL-specific work. | Boundary, ORM bypass, and concurrent update tests. |
| Collective reveal | Partial or inconsistent release; submission/membership timestamps. | Query all eligible entries only after unlock; no per-user unlock flag. A consistent read transaction can snapshot one request. Low complexity. | Simultaneous request and deterministic eligibility tests. |
| Memory timeline | Scattered dates; capsule/membership/reflection events. | Query a bounded union/projection ordered by UTC time, paginate; avoid duplicating text. Medium query design. | Sort, privacy-filter, pagination, and empty-state tests. |
| Prediction comparison | Free text alone is hard to revisit; prediction plus separate outcome/reflection. | Preserve original statement; link reflection with same owner/capsule constraint in service. Low complexity. | Cross-member/cross-capsule reference tests. |
| Activity history | Support and chronology need events without content leakage. | Append event type, actor, time, related IDs and allowlisted metadata; never store body text, tokens, or file URLs. Low complexity. | Verify expected events and inspect payload allowlist. |

## 9. Failure handling and observability

Use structured logs with request correlation ID, route, actor ID when authenticated, capsule ID where safe, event type, and failure class. Do not log message content, invitation token, password/reset token, file path, or private query values. Record audit events for sensitive transitions. Show actionable validation messages to the user while returning generic denial text to outsiders. Add health checks for database and storage connectivity without exposing configuration.

## 10. Deployment shape

For a class demonstration: one web process, PostgreSQL, private filesystem media directory, and SMTP or console email backend. For a real deployment: HTTPS reverse proxy, production secret management, PostgreSQL backups, private object storage or durable volume, malware/content scanning policy, and monitored email delivery. Celery/Redis are not default. Static assets may be public; private media may not.
