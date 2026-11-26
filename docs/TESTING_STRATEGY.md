# Testing Strategy

## 1. Test objectives

Testing should prove the product's central invariant: no unauthorized path can read sealed payloads, and the reveal boundary is enforced by authoritative server/database time. Tests should cover business rules, database integrity, route behavior, file delivery, timezone formatting, and responsive/accessibility expectations. The test plan is documentation only at this architecture stage; no test code or application code is included.

## 2. Test layers

### Unit tests

- Phase resolver for draft/accepting/sealed/revealed/cancelled, including equality at both boundaries.
- Eligibility function for joined/submitted/withdrawal timestamps.
- Reveal Engine action decisions for creator, own participant, other participant, outsider, invitee, withdrawn member, and staff.
- Invitation token digest, expiry, single-use transitions, normalized email handling, notification deduplication keys.
- Timezone conversion around DST and invalid/ambiguous local inputs.

### Model and database tests

- Required fields, choices, uniqueness, check constraints, foreign key behavior, and index-backed query shapes.
- One creator membership per capsule; one membership per user/capsule; one contribution per membership; one reflection per member/prediction.
- PostgreSQL trigger rejection of contribution, prediction, and attachment metadata inserts/edits/deletes at and after deadline, while normal pre-deadline writes work.
- Transaction rollback if any child record or file metadata save fails; storage compensation behavior.
- Row-lock/deadline race behavior using `TransactionTestCase` or equivalent and PostgreSQL (SQLite is not sufficient to prove PostgreSQL trigger/locking semantics).

### View/form tests

- Authentication redirects and safe `next` handling.
- Valid and invalid registration, login, dates, profile zone, contribution text, prediction fields, and invitation forms.
- Response privacy: assert forbidden response context/body does not contain another contribution's sentinel text, prediction statement, filename, or storage key.
- GET and POST authorization; CSRF enforced for mutations.
- Post/Redirect/Get and idempotent/replayed form behavior.

### Integration tests

- Create → publish → invite → accept → contribute → deadline → reveal → reflect timeline.
- Email outbox behavior with delivery success/failure and no duplicate notification.
- Private file upload → clean state → pre-reveal author download → unauthorized denial → eligible post-reveal download.
- Cancellation/revocation and withdrawal interactions, including pre- and post-seal cases.

### Security tests

- IDOR mutation of capsule, membership, contribution, prediction, reflection, notification, and attachment IDs.
- Direct/static URL, guessed storage key, alternate HTTP method, and modified request field attempts.
- XSS payload remains escaped; SQL injection strings are treated as data; CSRF blocks state changes.
- Token replay, expiry, wrong account, invitation email mismatch, and rate-limit cases.
- Upload spoofing, oversized content, invalid signatures, unsafe extensions, and pending/rejected scan state.
- Staff interface inspection for content/token leaks.

### UI/responsive/accessibility checks

- Manual viewport review at 360, 768, 1024, and 1440 CSS px, plus 200% zoom.
- Keyboard-only registration, invitation accept, contribution, countdown-to-reveal, and reflection.
- Reduced-motion behavior; screen-reader announcement of reveal/saved/error state; focus order and visible focus.
- Contrast and label/error association; no content hidden solely through CSS.

## 3. Required security and lifecycle cases

| ID | Test case | Setup/action | Expected result |
|---|---|---|---|
| TC-01 | A user cannot access another user's private capsule. | User A requests User B's capsule detail and nested contribution URLs using valid IDs. | Safe 404/403; no capsule-private metadata or payload in response. |
| TC-02 | A participant cannot read sealed contributions. | Before unlock, participant A requests participant B's contribution route and attachment route. | Denied; response contains no body, prediction text, file name, or bytes. |
| TC-03 | A creator cannot read other participants' sealed contributions. | Creator requests member payload through UI, direct URL, or changed nested IDs. | Denied before reveal; creator can still manage permitted metadata/invitations. |
| TC-04 | URL tampering cannot unlock a capsule. | Set `?unlocked=1`, modify route suffix/phase parameter, or client clock; server time remains before unlock. | Locked/countdown view; no protected child query/result. |
| TC-05 | A private attachment cannot be downloaded before reveal by a non-owner. | Guess/obtain another member's attachment UUID or storage key. | Denied with no bytes; storage is not publicly accessible. |
| TC-06 | Capsule unlock follows server time. | Freeze client clock before/after unlock while server/DB time crosses boundary. | Before exact instant denied; at/after instant authorized for active member. |
| TC-07 | Expired invitation cannot be reused. | Accept after expiry or replay accepted token. | No membership; invitation unavailable response; one terminal state only. |
| TC-08 | A participant cannot create, edit, or delete payload after sealing deadline. | Submit, update, or delete at exact deadline and after; also attempt direct DB insert/update/delete for contributions, predictions, and attachment metadata. | Service rejects at equality and later; PostgreSQL triggers reject late direct writes. |
| TC-09 | A non-member cannot access a collective capsule. | Request detail, reveal, prediction, timeline child, and attachment routes with valid IDs. | Safe denial for each; no data in HTML/context. |
| TC-10 | Notifications are not duplicated unnecessarily. | Trigger the same invitation/reveal event twice, including concurrent attempts. | One notification per user/dedupe key; retryable email state does not duplicate event. |

## 4. Additional edge and consistency cases

| ID | Scenario | Expected result |
|---|---|---|
| TC-11 | `published_at` is null. | Phase is draft regardless of future deadline; no invite/contribution acceptance. |
| TC-12 | `now == contribution_deadline`. | Phase is sealed; edit, new invitation, and new membership are rejected. |
| TC-13 | `now == unlock_at`. | Phase is revealed; all eligible contributions are visible in one request. |
| TC-14 | User withdraws before deadline after submitting. | Membership access revoked; entry excluded from revealed eligible set. |
| TC-15 | User withdraws after deadline before reveal. | User loses access; frozen qualifying entry remains visible to remaining active members, per documented assumption. |
| TC-16 | Two accept requests race with one invitation. | At most one membership and one accepted invitation; duplicate response is safe/idempotent. |
| TC-17 | Contribution save races with deadline. | Either transaction completes before deadline and is eligible, or it is rejected; no half-written payload. |
| TC-18 | Creator changes deadline after contribution exists. | Rejected in MVP; existing eligibility cannot be shifted by metadata edit. |
| TC-19 | Reflection links to another member's prediction. | Rejected and no reflection row is created. |
| TC-20 | Invitation email delivery fails after commit. | Pending invitation remains visible to creator with delivery failure; membership is not created. |
| TC-21 | Pending/rejected attachment scan state is requested. | Download denied even to owner/eligible member until clean; rejected file is not served. |
| TC-22 | Timezone has DST gap/overlap. | User receives explicit validation/choice; stored UTC instant is unambiguous. |
| TC-23 | Capsule is canceled while accepting. | Writes stop, invitations revoked, content unavailable, cleanup is idempotently queued. |
| TC-24 | Admin opens staff list/detail. | No contribution text, prediction statements, reflection bodies, raw tokens, or file keys appear. |
| TC-25 | User submits markup in text field. | Rendered output is escaped; no script execution. |
| TC-26 | Timeline contains mixed event times. | Events sorted by UTC instant, stable tie-breaker, paginated, and privacy-filtered. |

## 5. Test data and environment

Use factories for users, profiles, capsules, memberships, invitations, contributions, files, predictions, and reflections. Seed users with distinct sentinel strings to detect cross-user leaks. Freeze time through an injectable clock service for unit tests; integration tests must additionally exercise PostgreSQL database-time triggers. CI should run the project test suite against PostgreSQL, not only SQLite. Email should use Django's in-memory backend in tests; private storage should use a temporary test backend while preserving access-control path.

## 6. Release quality gates

Before a demo release: all critical authorization cases pass; date boundaries and trigger tests pass on PostgreSQL; migration integrity is clean; upload limit/validation tests pass; manual keyboard/reduced-motion review is completed; no private data is present in staff pages or logs. Before a real deployment: backup/restore and file retention procedures are verified, settings are hardened, dependency/security review is complete, and privacy/retention choices are approved.
