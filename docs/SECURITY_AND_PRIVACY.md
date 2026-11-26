# Security and Privacy Design

## 1. Security goals and boundary

The primary promise is application-level confidentiality until the reveal instant: only an author can read their own contribution before reveal; after reveal, active authorized members can read the collective eligible set. The system must resist guessed IDs, direct URLs, stale forms, altered request parameters, and client-clock changes.

This is not cryptographic time-lock encryption. Content is stored as application-readable data in PostgreSQL and private file storage. Django authorization gates normal application access. Database administrators, host operators, backups, and a compromised server may have privileged access. Transport encryption, disk encryption, key management, staff access control, and backups belong to deployment operations. Do not market the product as end-to-end encrypted or as technically incapable of revealing content early.

## 2. Threat model

### Protected assets

- Sealed contribution text, predictions, and attachments.
- Account credentials, email addresses, invitation tokens, and password reset links.
- Capsule membership/identity and private reflections.
- Integrity of deadlines, membership, contribution ownership, and reveal eligibility.

### Adversaries and failure modes

- A curious participant or creator changes an ID, URL, form field, or HTTP method to inspect another entry.
- An unauthenticated person opens a forwarded invitation or guessed attachment path.
- A stale form or concurrent request races the contribution deadline.
- A malicious upload contains an executable/polyglot payload or oversized content.
- A compromised account reuses invitation/reset links or triggers notification abuse.
- A template accidentally renders protected data before authorization; logs or admin pages leak private content.
- A scheduler or browser clock is wrong, unavailable, or manipulated.

### Out of scope for the application guarantee

Physical coercion, compromised user devices, screenshots after lawful reveal, database operator access, and host compromise cannot be prevented by ordinary Django authorization. These limitations must be stated honestly.

## 3. Authentication and session security

- Create a custom Django user model before initial migrations. Normalize email and enforce case-insensitive uniqueness. Use Django password hashers and password validators; never log or store raw passwords.
- Require verified email before capsule creation and invitation acceptance. Verification links are signed, scoped, single-use, and expire.
- Use Django session authentication with HTTPS-only secure cookies in production, `HttpOnly`, appropriate `SameSite`, session rotation after login, secure logout, and finite idle/absolute lifetime appropriate to deployment.
- Configure `ALLOWED_HOSTS`, trusted origins, secure proxy headers carefully, `DEBUG=False`, secret management outside source control, and HSTS only after HTTPS is stable.
- Use Django password reset flow and invalidate or expire relevant sessions after credential change. Avoid account enumeration in login/reset responses.
- Rate-limit login, registration, password reset, invitation creation/acceptance, and attachment download attempts. A simple database/cache-backed limiter is sufficient for MVP; define limits and monitor abuse.

## 4. Authorization and IDOR prevention

Random UUIDs lower casual enumeration but do not authorize. Every capsule object is resolved through current membership, and every operation names the action being authorized. Do not fetch an unscoped object and rely on hidden buttons or templates.

**Required policy checks:**

| Action | Required condition |
|---|---|
| Read capsule metadata | Active membership; pending invitee receives only a minimal invitation preview. |
| Read own pre-reveal contribution | Authenticated active owning membership; only its contribution. |
| Edit contribution/prediction/attachment | Owning active membership; current DB time before deadline; capsule not cancelled. |
| Read another member's contribution | Current DB time at/after unlock; active requesting membership; contribution meets eligibility rules. |
| Download attachment | Same ownership/reveal and eligibility policy as parent contribution; clean attachment state. |
| Manage metadata/invitations | Creator membership; capsule accepting (narrow metadata changes may be draft-only or accepting). |
| Write reflection | Active author membership; reveal available; linked prediction belongs to same member/capsule. |
| Staff operation | Explicitly allowlisted metadata action; no implicit content exception. |

Use scoped querysets for nested resources, verify parent/child ownership in services, and return safe 404/403 errors. Check authorization on both GET and POST. Do not include other contribution fields in page context, embedded JSON, HTML data attributes, accessibility labels, page source, analytics, or logs prior to reveal.

## 5. Time-based access control and reveal protocol

1. Persist all instants as aware UTC `timestamptz`, with Django `USE_TZ=True`.
2. Treat the database clock as authoritative for boundary-sensitive writes and access decisions. Use a single transaction's locked view of state; use PostgreSQL `clock_timestamp()` when actual wall-clock time rather than transaction-start time is required at the deadline.
3. Derive phases: draft if unpublished; accepting if published and `now < contribution_deadline`; sealed if `contribution_deadline <= now < unlock_at`; revealed if `now >= unlock_at`; cancellation is an explicit terminal gate.
4. Check time on every protected content or file request. A browser countdown is decoration only. A scheduled job may queue reminder email but never flips authorization or is required for the first valid reveal request.
5. Validate `published_at < contribution_deadline < unlock_at`. In MVP, do not permit changing dates after a contribution has been submitted, and do not permit reopening a passed deadline.
6. Use `transaction.atomic()` and `select_for_update()` on the capsule row for mutations and invitation acceptance. Recheck server/database time inside the transaction to close the stale-form race.
7. PostgreSQL triggers on contribution, prediction, and attachment metadata tables reject ordinary insert/update/delete at or after the deadline. Document a narrowly controlled retention purge path separately. The trigger complements, but does not replace, service authorization.
8. At reveal, query the entire eligible set at once: submitted no later than deadline; membership joined by deadline; not withdrawn by deadline. Order by submission time then stable ID. Current active membership controls who may request the collection.
9. Equality is explicit: at `now == contribution_deadline`, edits are denied; at `now == unlock_at`, reveal is allowed.
10. Render dates in the recipient's IANA zone while retaining UTC instants. Show timezone abbreviation/offset in date-setting and countdown context to prevent ambiguous local times and daylight-saving confusion.

### Collective reveal guarantees

The application guarantees a single policy-defined release instant, not a cryptographic simultaneous release. If two members request around the boundary, requests evaluated before `unlock_at` are denied and requests evaluated at/after are allowed. Because reveal is a query over immutable eligible rows, one request cannot see a partially “released” subset due to an asynchronous batch job. Database isolation gives each request a consistent snapshot; no per-contribution unlock flag exists.

## 6. Sealing and race handling

The contribution service locks the capsule, verifies active ownership, checks authoritative time, then saves all related rows in one transaction. The deadline trigger independently rejects payload insertion or mutation if a code path bypasses the service. Ensure trigger coverage includes child prediction and attachment metadata changes; file object replacement/deletion is controlled by the storage service and must not be exposed through public paths. A stale page may still display editable controls, but its POST must fail after the server-side recheck.

If cancellation or membership withdrawal races submission, lock the relevant capsule/membership rows in a consistent order. Define one lock order across services to avoid deadlocks. Database constraints remain the final defense for unique memberships and one contribution per membership.

## 7. CSRF, XSS, SQL injection, and browser security

- Keep Django CSRF middleware enabled; include `{% csrf_token %}` in every state-changing form. Do not use GET for state changes.
- Rely on Django template autoescaping. Render plain text with escaping and line breaks; if rich text is introduced, sanitize with a maintained allowlist before rendering. Avoid `safe` on user-supplied values.
- Use the Django ORM and bound query parameters. Any necessary raw SQL must use parameterized queries and be reviewed; never interpolate user input into SQL identifiers/clauses.
- Set a conservative Content Security Policy where deployment allows, `X-Content-Type-Options: nosniff`, frame protection, referrer policy, and safe content disposition on file responses.
- Avoid third-party scripts and remote assets that can observe page content. If Chart.js is later used, bundle/pin an audited version and send only aggregate data that the user is allowed to see.

## 8. Upload validation and private storage

- Allow only a small documented set of images and common document formats for MVP; reject executable, archive, script, and ambiguous formats.
- Enforce request, per-file, per-capsule, and per-user size/count limits at reverse proxy and Django layers.
- Validate extension, reported MIME, server-detected MIME, and magic bytes; normalize image files with Pillow where appropriate and strip unnecessary metadata. Treat office/PDF documents as potentially active; serve as download (`attachment`) unless safe inline rendering is explicitly required.
- Generate random storage keys; never use user filename as a filesystem path. Store media outside static/public roots and disable directory listing/public ACLs.
- Scan files where practical; until clean, `scan_state` is pending and download is denied. Do not promise malware detection if no scanner is installed.
- Download endpoint authenticates and checks the Reveal Engine before storage read. Apply the same decision to thumbnails and derivatives. Avoid long-lived public/signed URLs; if signed URLs are needed, keep them short-lived and minted after authorization.
- Use safe filenames in `Content-Disposition`, correct content type, and `nosniff`. Log metadata only, not file bytes or sensitive names.

## 9. Invitation and account recovery token security

Generate invitation tokens with a cryptographically secure random generator (at least 256 bits), URL-safe encoding, and a short documented expiry. Store a one-way digest, compare in constant time where applicable, scope the token to one capsule and normalized target email, and consume it atomically. Never log the raw link. Do not accept from a different account, after expiry, after revocation, or after sealing. Resends invalidate earlier pending tokens or issue a new current token according to a documented policy. Password reset and email verification use Django's established token mechanisms and generic responses.

## 10. Privacy and role-specific treatment

- **Creator:** metadata and invitations only before reveal; creator's own entry is visible to them; no inspection of others' private payload.
- **Participant:** own entry before reveal; all eligible entries after reveal while active.
- **Invitee:** only minimal invitation-safe fields before acceptance; no membership/content access.
- **Withdrawn member:** no further capsule access. A contribution withdrawn before deadline is ineligible; after deadline the frozen contribution remains for remaining members under the stated retention assumption.
- **Administrator:** staff UI excludes content bodies, prediction statements, reflection body, file keys, invitation tokens. Staff actions are logged. Break-glass production access should require operational controls and is outside normal product behavior.
- **Email:** notification content should be minimal and should not contain sealed messages or attachment links. An email subject can state that an invitation or reveal is available.

## 11. Timezone handling

Store instants in UTC and use Django's timezone utilities. User timezone must be an IANA identifier validated with `zoneinfo`. When creating a capsule, show the selected timezone and resulting UTC instant in confirmation. Handle ambiguous/nonexistent local times around DST by requiring a clear choice or rejecting the ambiguous input; never silently shift an unlock. A countdown can derive from an API/server-provided remaining duration, but only the server authorizes access.

## 12. Rate limits, monitoring, and logs

Apply rate limits to authentication, invitation operations, resend requests, token checks, and repeated file downloads. Use generic error responses to avoid confirming account/capsule existence. Security logs should include actor ID, action, capsule/object IDs, decision code, request ID, and timestamp where appropriate, but not private content, raw tokens, passwords, reset links, or storage credentials. Keep audit metadata bounded and allowlisted. Alert on repeated denied requests and upload rejections without exposing the payload in alerts.

## 13. Backups, retention, and operational privacy

Database backups and private media backups must have documented access and retention controls. Backups preserve sealed content and therefore need protections equivalent to the live database. Define restore testing, deletion propagation, encryption-at-rest/key ownership, and retention before public deployment. Account deletion cannot blindly cascade through collaborative history; choose anonymization/purge semantics with legal and product review. The MVP design deliberately records this as unresolved rather than promising erasure behavior it does not implement.
