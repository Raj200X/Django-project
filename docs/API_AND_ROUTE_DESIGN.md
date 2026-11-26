# Route and Request Design

## 1. Conventions

The initial product is server-rendered Django, not a public REST API. Routes return HTML pages, form redirects, or protected file responses. State changes use POST with CSRF; identifiers never substitute for authorization. Named route patterns below are illustrative Django `path()` patterns. Login is required unless explicitly marked guest. For protected objects, resolve the capsule through membership and apply the Reveal Engine before loading protected payload fields. Use 404 for inaccessible object IDs where avoiding existence disclosure is useful; use 403 for an authenticated action that is clearly disallowed after a safe object context is established.

Common validation errors return the form with 400-style validation state; successful POST uses Post/Redirect/Get. Stale phase/deadline conflict returns a safe message (409 conceptually, usually an HTML response) and does not mutate data. CSRF failure is handled by Django.

## 2. Authentication and account routes

| Method | URL | Purpose | Auth / authorization | Inputs | Success | Errors |
|---|---|---|---|---|---|---|
| GET, POST | `/accounts/register/` | Create account | Guest | email, display name, password | Redirect to verification notice | Invalid fields, duplicate normalized email, rate limit |
| GET, POST | `/accounts/login/` | Authenticate | Guest | email/password, `next` allowlisted local path | Redirect to dashboard/allowed next | Generic invalid login, inactive account, rate limit |
| POST | `/accounts/logout/` | End session | Registered user | CSRF | Redirect to landing | CSRF / expired session |
| GET, POST | `/accounts/password-reset/` | Request reset | Guest | email | Generic confirmation | Rate limit; generic response prevents enumeration |
| GET, POST | `/accounts/password-reset/<uid>/<token>/` | Set new password | Guest with valid token | token, new password | Login page | Expired/invalid token |
| GET, POST | `/accounts/verify/<token>/` | Verify email | Guest or authenticated matching account | opaque verification token | Verification confirmation | Expired, used, wrong account |

## 3. Dashboard and capsule routes

| Method | URL | Purpose | Auth / authorization | Inputs | Success | Errors |
|---|---|---|---|---|---|---|
| GET | `/dashboard/` | Personal summary and next reveal | Registered user | optional page/filter | Dashboard scoped to current user | Login redirect |
| GET | `/capsules/` | List memberships/capsules | Registered user | phase, archived, search, page | Paginated member-scoped list | Invalid filter falls back or validation message |
| GET, POST | `/capsules/new/` | Create draft | Registered user | kind, title, description, dates, timezone, cover | Redirect to own details | Invalid fields, invalid ordering, unsafe cover |
| GET | `/capsules/<uuid:capsule_id>/` | Capsule details/locked/reveal router | Active member | ID | Return appropriate state based on server time | 404 nonmember/withdrawn; canceled state; safe not found |
| GET, POST | `/capsules/<uuid:capsule_id>/edit/` | Edit permitted metadata | Creator; phase-specific policy | allowed metadata and dates | Redirect to details | 404, invalid dates, 409 after submitted content or deadline |
| POST | `/capsules/<uuid:capsule_id>/publish/` | Publish draft | Creator | CSRF | Redirect to accepting capsule | Invalid phase/date or stale deadline |
| POST | `/capsules/<uuid:capsule_id>/cancel/` | Cancel draft/accepting capsule | Creator; pre-seal only | CSRF, confirmation | Redirect to canceled details; revoke pending invitations | 404, phase conflict, repeated cancellation idempotently handled |
| POST | `/capsules/<uuid:capsule_id>/archive/` | Archive for current member | Active member; revealed only | CSRF | Redirect to archived list | 404, not revealed |
| POST | `/capsules/<uuid:capsule_id>/unarchive/` | Restore from member archive | Active member | CSRF | Redirect to details | 404 |

Personal capsules use the same detail/contribution route family but cannot invite other users. Capsule detail chooses locked/countdown/reveal presentation after policy check; it does not trust a `?unlocked=1` parameter.

## 4. Invitations and memberships

| Method | URL | Purpose | Auth / authorization | Inputs | Success | Errors |
|---|---|---|---|---|---|---|
| GET | `/invitations/<token>/` | Safe invite preview | Guest or user | token in path | Minimal capsule title/date/inviter and sign-in/accept prompt | Invalid/expired/revoked token, no payload fields |
| POST | `/capsules/<uuid:capsule_id>/invitations/` | Invite by email | Creator membership; accepting phase | email, CSRF | Redirect with pending status; email queued | 404, sealed, duplicate pending, invalid email, rate limit |
| POST | `/invitations/<uuid:invitation_id>/revoke/` | Revoke pending invite | Creator of parent capsule | CSRF | Redirect to member management | 404, already terminal, sealed policy |
| POST | `/invitations/<token>/accept/` | Accept invite | Authenticated, verified matching email | CSRF, token | Atomic membership creation then capsule redirect | Invalid/expired/replay/wrong email/sealed; no membership |
| POST | `/invitations/<token>/decline/` | Decline invite | Authenticated matching user or safe token confirmation | CSRF | Confirmation | Invalid/expired/terminal token |
| POST | `/capsules/<uuid:capsule_id>/leave/` | Withdraw membership | Active non-creator participant; before deadline | CSRF | Access revoked; own pre-deadline contribution becomes ineligible | 404, creator leave restriction, sealed conflict |

The raw invite token is never a query parameter, is never logged, and is not stored in the database. GET preview does not consume the invitation; acceptance is a POST with CSRF.

## 5. Contributions and protected content

| Method | URL | Purpose | Auth / authorization | Inputs | Success | Errors |
|---|---|---|---|---|---|---|
| GET, POST | `/capsules/<uuid:capsule_id>/contribution/` | View/edit current user's entry | Active owning membership; write only while accepting | letter, group message, predictions, upload/removal IDs, CSRF | Author-only saved confirmation | 404, sealed conflict, invalid form/file, wrong child ID |
| GET | `/capsules/<uuid:capsule_id>/reveal/` | Reveal eligible collection | Active membership and `now >= unlock_at` | no client-controlled time/phase | Collective reveal HTML | 404/403, not yet unlocked, canceled |
| GET | `/attachments/<uuid:attachment_id>/download/` | Download protected file | Same policy as associated contribution; clean status | attachment ID | Authorized streamed bytes | 404/403, not yet unlocked, pending/rejected scan, missing storage object |
| GET | `/capsules/<uuid:capsule_id>/attachments/<uuid:attachment_id>/preview/` | Optional safe image preview | Same policy as download; image allowlist | IDs | Private response | 404/403, invalid type; may be omitted from MVP |

Do not place a media storage key or public file URL in templates. For access before reveal, only the contributor can reach their own attachment. After reveal, the active authorized member can reach files belonging to eligible submitted entries.

## 6. Predictions, reflections, and timeline

| Method | URL | Purpose | Auth / authorization | Inputs | Success | Errors |
|---|---|---|---|---|---|---|
| GET | `/predictions/` | Current user's predictions across capsules | Registered user; each row is scoped to author's active/visible membership | category, outcome, page | Paginated prediction list | Invalid filter |
| GET, POST | `/capsules/<uuid:capsule_id>/predictions/new/` | Add a prediction to own contribution | Active owning membership; accepting only | statement, category, expected date, CSRF | Redirect to own contribution | 404, sealed, invalid category/date |
| GET, POST | `/predictions/<uuid:prediction_id>/reflection/` | Create/update own post-reveal reflection | Authenticated author membership; reveal available | outcome, body, CSRF | Redirect to prediction/capsule | 404, pre-reveal, cross-owner link, validation error |
| GET, POST | `/capsules/<uuid:capsule_id>/reflections/new/` | Add general private reflection | Active membership; revealed | body, CSRF | Redirect to reflection/timeline | 404, pre-reveal, withdrawn |
| GET | `/timeline/` | Personal chronological events | Registered user | range/type/page | Paginated own timeline; only visible group events | Invalid filter |

Predictions are created as part of the member's sealed contribution. A separate creation route is a convenience; it must call the same contribution service and policy. Reflection routes never expose another author's private reflection.

## 7. Notifications, profile, and administrative routes

| Method | URL | Purpose | Auth / authorization | Inputs | Success | Errors |
|---|---|---|---|---|---|---|
| GET | `/notifications/` | List current user's notifications | Registered user | page, unread | Paginated list | Invalid filter |
| POST | `/notifications/<uuid:notification_id>/read/` | Mark one read | Recipient only | CSRF | Redirect to notification target/list | 404 other user's ID |
| POST | `/notifications/read-all/` | Mark all current user's read | Registered user | CSRF | Redirect to list | CSRF/session issue |
| GET, POST | `/profile/` | Edit profile/preferences | Current user | display name, timezone, preferences | Saved settings | Invalid zone/name |
| GET, POST | `/profile/change-password/` | Change password | Current user, current password recheck | current/new password, CSRF | Confirmation/session policy | Invalid current password, weak password |
| GET | `/staff/` | Operational dashboard | Staff permission | filters | Sanitized operational metrics | 403 nonstaff |
| GET, POST | `/staff/users/<uuid:user_id>/` | Manage account state | Explicit staff permission | allowlisted status fields | Safe metadata update | 403, invalid state |

Django admin may provide account/domain operations but must exclude private content and tokens from list/detail/search/export fields. Staff routes do not inherit a content bypass.

## 8. Error and response conventions

- Anonymous user on a login-required page: redirect to login with a safe local `next` path.
- Outsider/withdrawn member guessing an object: 404 with generic copy.
- Active user attempts an operation unavailable by phase: safe phase message; no payload returned; HTTP conflict semantics for stale POST.
- Invalid form: re-render with field-level errors and preserved safe values; never echo raw file bytes or token.
- Email failure: show operation success if the invitation record exists, with delivery status/try-again path; do not create duplicate invitations automatically.
- Attachment unavailable: generic response; log storage failure with internal correlation ID only.
