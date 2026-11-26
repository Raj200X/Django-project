# Database Design

## 1. Conventions

PostgreSQL is the source of truth. Django model fields map to the types below; exact physical SQL types depend on Django/PostgreSQL versions. All timestamps are `timestamptz` (Django `DateTimeField`, aware UTC, `USE_TZ=True`). Use UUID primary keys for externally addressable domain objects to reduce enumeration; UUIDs are identifiers, not authorization. User IDs may also be UUIDs. Money, counters, or redundant phase values are not needed.

Use `on_delete=PROTECT` for a user/capsule relationship when deletion would erase sealed group history. A future account erasure workflow must explicitly anonymize or purge affected records according to an approved retention policy. Invitations may cascade with capsule cancellation/deletion. Activity records may use nullable actor references to preserve system events after account anonymization. No direct public media URL is stored.

## 2. Entity inventory and attributes

### 2.1 `User`

**Purpose:** Authentication principal and owner of personal data. Use a custom model derived from Django `AbstractUser` before initial migrations; email is the login identifier in the recommended design (`USERNAME_FIELD='email'`; remove/disable the unused username field consistently).

| Attribute | Type | Null? | Constraints / notes |
|---|---|---:|---|
| `id` | UUID PK | No | Generated server-side. |
| `email` | varchar(254) | No | Normalized lowercase; unique case-insensitive. Use `citext` or unique functional `lower(email)` index; choose one consistently. |
| `password` | varchar | No | Django encoded hash only. |
| `display_name` | varchar(80) | No | Trimmed; not used as identity. |
| `is_active`, `is_staff`, `is_superuser` | boolean | No | Django auth flags; staff is not a content-policy bypass. |
| `email_verified_at` | timestamptz | Yes | Set only after valid verification. |
| `date_joined`, `last_login` | timestamptz | No/Yes | Django auth timestamps. |

**Indexes:** unique normalized email; ordinary Django auth indexes. **Relationships:** one-to-one profile; many-to-many capsules through membership; one-to-many invitations sent/received, contributions via memberships, reflections, notifications, activity events.

### 2.2 `UserProfile`

**Purpose:** Preferences separated from credentials.

| Attribute | Type | Null? | Constraints / notes |
|---|---|---:|---|
| `user_id` | UUID PK/FK | No | One-to-one User; `CASCADE` only if the explicit account-erasure workflow permits it. |
| `timezone` | varchar(64) | No | Valid IANA zone, default `UTC`; validate against `zoneinfo`. |
| `avatar_key` | varchar(255) | Yes | Optional private or sanitized image reference; no arbitrary URL. |
| `email_notifications` | boolean | No | Preference, default true. |
| `created_at`, `updated_at` | timestamptz | No | Audit timestamps. |

**Indexes:** none beyond PK. **Relationships:** exactly one User.

### 2.3 `Capsule`

**Purpose:** Shared identity, timing, and lifecycle inputs. Phase is derived and not stored as a mutable status field.

| Attribute | Type | Null? | Constraints / notes |
|---|---|---:|---|
| `id` | UUID PK | No | Opaque identifier. |
| `creator_id` | UUID FK → User | No | `PROTECT`; immutable after creation. |
| `kind` | varchar(16) | No | `personal` or `collective`, check constraint. |
| `title` | varchar(120) | No | Nonblank after trim. |
| `description` | text | Yes | Escaped plain text or sanitized limited markup. |
| `cover_key` | varchar(255) | Yes | Opaque key in private media storage. |
| `display_timezone` | varchar(64) | No | IANA zone used to communicate dates; does not change stored instants. |
| `created_at` | timestamptz | No | Creation instant. |
| `published_at` | timestamptz | Yes | Null means draft; set once when published. |
| `contribution_deadline` | timestamptz | No | Submission/invitation cutoff. |
| `unlock_at` | timestamptz | No | Common reveal instant; must be after deadline. |
| `cancelled_at` | timestamptz | Yes | Explicit cancellation terminal marker; permitted only before sealing by service. |
| `cancellation_reason_code` | varchar(32) | Yes | Allowlisted non-sensitive operational reason, not arbitrary private text. |

**Constraints:** check `unlock_at > contribution_deadline`; if `published_at` non-null then it is before deadline; check personal capsules have exactly creator membership through service/constraint strategy; creator immutable. Conditional lifecycle invariant involving current time is enforced in services, not a static DB check. **Indexes:** `(creator_id, created_at DESC)`, `(unlock_at)` for upcoming reveal queries, partial `(contribution_deadline)` where published and not canceled. **Relationships:** one creator; one-to-many memberships, invitations, activity events; one-to-many contributions indirectly through membership.

### 2.4 `CapsuleMembership`

**Purpose:** Represents one user's relationship to one capsule; central join for access and per-user archive state.

| Attribute | Type | Null? | Constraints / notes |
|---|---|---:|---|
| `id` | UUID PK | No |  |
| `capsule_id` | UUID FK → Capsule | No | `PROTECT` for sealed-history integrity. |
| `user_id` | UUID FK → User | No | `PROTECT`. |
| `role` | varchar(16) | No | `creator` or `participant`. |
| `joined_at` | timestamptz | No | Acceptance time; creator membership uses capsule creation time. |
| `withdrawn_at` | timestamptz | Yes | Access revocation/withdrawal time. |
| `archived_at` | timestamptz | Yes | Per-user archive marker, only after reveal. |

**Constraints:** unique `(capsule_id, user_id)`; check role allowlist; one creator membership per capsule via partial unique index on `capsule_id WHERE role='creator'`; creator membership user must equal capsule creator (cross-table invariant enforced in service and consistency check). **Indexes:** `(user_id, joined_at DESC)`, `(capsule_id, role)`, partial active-membership `(capsule_id,user_id) WHERE withdrawn_at IS NULL`. **Relationships:** many-to-many User↔Capsule; one optional contribution per membership; one-to-many reflections.

### 2.5 `CapsuleInvitation`

**Purpose:** A scoped, single-use invitation lifecycle, distinct from accepted membership.

| Attribute | Type | Null? | Constraints / notes |
|---|---|---:|---|
| `id` | UUID PK | No |  |
| `capsule_id` | UUID FK → Capsule | No | `CASCADE` only if a capsule is explicitly purged. |
| `inviter_id` | UUID FK → User | No |  |
| `invited_email` | varchar(254) | No | Normalized target address. |
| `invited_user_id` | UUID FK → User | Yes | Set after matching verified account exists; nullable before registration. |
| `token_digest` | char(64) | No | SHA-256 digest of high-entropy raw token; raw token never stored. |
| `status` | varchar(12) | No | pending, accepted, declined, revoked. Expiration is derived from `expires_at`; acceptance checks time directly. |
| `delivery_state` | varchar(12) | No | queued, sent, failed; tracks invitation email delivery independently of acceptance. Resending rotates the token digest. |
| `created_at`, `expires_at` | timestamptz | No | `expires_at > created_at`. |
| `accepted_at`, `revoked_at`, `declined_at` | timestamptz | Yes | At most one terminal transition. |

**Constraints:** unique token digest; partial unique pending invite `(capsule_id, invited_email) WHERE status='pending'`; check target user email matches at acceptance in service. **Indexes:** `(capsule_id,status)`, `(invited_email,status)`, unique digest. **Relationships:** many invitations per capsule and inviter; successful acceptance creates one membership and sets accepted status in a single transaction.

### 2.6 `CapsuleContribution`

**Purpose:** One member-owned sealed payload container.

| Attribute | Type | Null? | Constraints / notes |
|---|---|---:|---|
| `id` | UUID PK | No |  |
| `membership_id` | UUID unique FK → CapsuleMembership | No | One aggregate per membership; `PROTECT`. |
| `letter_text` | text | Yes | Private to author until reveal; plain text in MVP. |
| `group_message` | text | Yes | Optional group-facing contribution; remains sealed like letter. |
| `state` | varchar(12) | No | draft or submitted; not a lifecycle phase. |
| `created_at`, `updated_at` | timestamptz | No |  |
| `submitted_at` | timestamptz | Yes | Set on first successful submission; current content may be revised until deadline. |

**Constraints:** `state='submitted'` iff `submitted_at IS NOT NULL`; database trigger forbids late insert/update/delete after capsule deadline; an eligible record must be submitted by deadline. **Indexes:** membership unique; partial `(submitted_at)` for submitted rows. **Relationships:** one membership; many attachments and predictions. `capsule_id` is resolved through membership to avoid duplicated capsule ownership.

### 2.7 `CapsuleAttachment`

**Purpose:** Private file metadata associated with a contribution.

| Attribute | Type | Null? | Constraints / notes |
|---|---|---:|---|
| `id` | UUID PK | No |  |
| `contribution_id` | UUID FK → CapsuleContribution | No | `PROTECT`; never publicly addressable. |
| `storage_key` | varchar(255) | No | Random, opaque, unique key; not original filename. |
| `original_name` | varchar(255) | No | Sanitized basename for display/download only. |
| `detected_mime_type` | varchar(127) | No | Set by server-side detection. |
| `byte_size` | bigint | No | Check `byte_size > 0` and configured maximum in service. |
| `sha256` | char(64) | No | Integrity checksum; not authorization. |
| `scan_state` | varchar(12) | No | pending, clean, rejected; clean required for download. |
| `created_at`, `deleted_at` | timestamptz | No/Yes | Soft delete may be used for cleanup audit. |

**Constraints:** unique storage key; trigger blocks insert/mutation/delete after deadline except controlled retention cleanup; storage lifecycle coordinated with row deletion. **Indexes:** `(contribution_id, created_at)`. **Relationships:** many attachments per contribution.

### 2.8 `Prediction`

**Purpose:** A structured statement preserved as part of a member contribution.

| Attribute | Type | Null? | Constraints / notes |
|---|---|---:|---|
| `id` | UUID PK | No |  |
| `contribution_id` | UUID FK → CapsuleContribution | No | Owner is inherited through contribution. |
| `statement` | text | No | Original prediction, immutable after seal. |
| `category` | varchar(24) | No | Career, education, personal, relationship, world, other (controlled choices). |
| `expected_by_date` | date | Yes | Date without time when expectation is relevant. |
| `created_at` | timestamptz | No |  |

**Constraints:** trigger blocks insert/update/delete after parent capsule deadline; max prediction count is service-level. **Indexes:** `(contribution_id, category)`. **Relationships:** many predictions per contribution; zero/many reflections can reference prediction (MVP recommends at most one current reflection per member/prediction, enforced unique pair).

### 2.9 `Reflection`

**Purpose:** Post-reveal outcome and private note by a member.

| Attribute | Type | Null? | Constraints / notes |
|---|---|---:|---|
| `id` | UUID PK | No |  |
| `membership_id` | UUID FK → CapsuleMembership | No | Reflection author. |
| `prediction_id` | UUID FK → Prediction | Yes | Null means general capsule reflection. |
| `outcome` | varchar(16) | Yes | achieved, partly, not_yet, changed, unknown; required when prediction-linked. |
| `body` | text | No | Private to author in MVP. |
| `created_at`, `updated_at` | timestamptz | No |  |

**Constraints:** unique `(membership_id, prediction_id)` where prediction is non-null (one editable reflection per prediction); service verifies referenced prediction's contribution belongs to same membership/capsule; reflection creation requires revealed state. **Indexes:** `(membership_id, created_at DESC)`, `(prediction_id)`. **Relationships:** many reflections per membership; optional one prediction link.

### 2.10 `Notification`

**Purpose:** In-app delivery state and deduplication for a user.

| Attribute | Type | Null? | Constraints / notes |
|---|---|---:|---|
| `id` | UUID PK | No |  |
| `user_id` | UUID FK → User | No | Recipient. |
| `capsule_id` | UUID FK → Capsule | Yes | Nullable for account-level notices. |
| `kind` | varchar(32) | No | Allowlisted event code. |
| `dedupe_key` | varchar(180) | No | Unique per recipient; deterministic event key. |
| `created_at`, `read_at` | timestamptz | No/Yes |  |
| `email_state` | varchar(12) | No | not_requested, queued, sent, failed, skipped. |

**Indexes:** unique `(user_id,dedupe_key)`, `(user_id,created_at DESC)`, partial unread `(user_id,created_at) WHERE read_at IS NULL`. **Relationships:** many per user; optional capsule.

### 2.11 `ActivityLog`

**Purpose:** Minimal event history and operational audit without storing private content.

| Attribute | Type | Null? | Constraints / notes |
|---|---|---:|---|
| `id` | bigserial PK | No | Append-only in normal application flows. |
| `capsule_id` | UUID FK → Capsule | Yes | Nullable after retention/purge. |
| `actor_id` | UUID FK → User | Yes | Null for system event or anonymization. |
| `event_type` | varchar(40) | No | Allowlisted code: created, published, invitation_sent, invitation_accepted, contribution_submitted, sealed_boundary_observed, reveal_available, canceled, reflection_added, etc. |
| `object_id` | UUID | Yes | Related object identifier; not a polymorphic FK. |
| `occurred_at` | timestamptz | No | Database/application authoritative UTC instant. |
| `metadata` | jsonb | No | Allowlisted scalar codes/IDs only; never body, email token, private file URL, or full email by default. |

**Indexes:** `(capsule_id, occurred_at)`, `(actor_id, occurred_at DESC)`, `(event_type, occurred_at DESC)`. **Relationships:** many events per capsule and actor. Retention duration is an operational decision.

## 3. Relationships and cardinality

```mermaid
erDiagram
    USER ||--|| USER_PROFILE : has
    USER ||--o{ CAPSULE : creates
    CAPSULE ||--|{ CAPSULE_MEMBERSHIP : includes
    USER ||--o{ CAPSULE_MEMBERSHIP : joins
    CAPSULE ||--o{ CAPSULE_INVITATION : invites
    USER ||--o{ CAPSULE_INVITATION : sends
    USER o|--o{ CAPSULE_INVITATION : is_target
    CAPSULE_MEMBERSHIP ||--o| CAPSULE_CONTRIBUTION : owns
    CAPSULE_CONTRIBUTION ||--o{ CAPSULE_ATTACHMENT : contains
    CAPSULE_CONTRIBUTION ||--o{ PREDICTION : records
    CAPSULE_MEMBERSHIP ||--o{ REFLECTION : writes
    PREDICTION o|--o{ REFLECTION : revisited_by
    USER ||--o{ NOTIFICATION : receives
    CAPSULE o|--o{ NOTIFICATION : concerns
    USER o|--o{ ACTIVITY_LOG : performs
    CAPSULE o|--o{ ACTIVITY_LOG : records
```

In Mermaid ER notation, a circle at one end indicates optionality; the diagram shows a user with zero or one profile, a capsule with at least one membership (its creator), and each membership with zero or one contribution. Cross-table rules (creator row matches creator ID; a reflection's prediction belongs to its membership) are enforced by services and integrity tests unless implemented as composite foreign keys/triggers.

### One-to-one

- User ↔ UserProfile.
- CapsuleMembership ↔ CapsuleContribution (optional until a participant starts contributing; unique membership FK).

### One-to-many

- Capsule → memberships, invitations, activity, notifications.
- Membership → contribution (zero or one), reflections.
- Contribution → attachments and predictions.
- Prediction → reflections.
- User → memberships, invitations, notifications, activity events.

### Many-to-many

- User ↔ Capsule through `CapsuleMembership`; this join entity carries role, join/withdraw/archive times and is the authorization anchor.

## 4. Integrity, indexes, and privacy rules

1. Use foreign keys for all ownership links; avoid storing `capsule_id` redundantly on contribution, prediction, or attachment unless a measured query need justifies a composite-key design.
2. Keep role/cardinality invariants in unique/check constraints where possible. Use services for cross-row invariants, with transaction locks and integrity tests.
3. `Capsule.phase` is derived from `published_at`, `contribution_deadline`, and `unlock_at`; no `is_locked`, `is_sealed`, or `is_revealed` booleans that can disagree.
4. `CapsuleMembership.archived_at` is personal and must not be a Capsule field.
5. Invitation status can be derived as expired from `expires_at`, but terminal accepted/declined/revoked states are stored. Do not rely on a periodic task to mark expiration before rejecting acceptance.
6. Attachments reference contributions, so the same Reveal Engine can find the owning membership and capsule. Random storage keys prevent guessing but are not an access control substitute.
7. Contribution, prediction and attachment-row triggers should reject inserts, updates, and deletes once `clock_timestamp() >= contribution_deadline`. A separate retention/purge operation is privileged, explicit, and audited; it must not be confused with an ordinary update.
8. Post-reveal reflections are separate mutable rows. They do not mutate original sealed predictions.
9. Activity metadata is allowlisted and bounded. Never copy private content into event JSON.

## 5. Normalization considerations

The design is approximately third normal form for transactional data: profile settings live outside user credentials; membership relationship attributes live on the join table; invitations are not represented as fake memberships; one contribution belongs to a membership; predictions and attachments are child rows; reflections are separate from original predictions; and notification/event records are independent. The design intentionally avoids duplicating capsule ownership fields down the contribution tree. Read models such as a timeline can join or union event sources; if later cached, they are disposable projections with a documented invalidation strategy.

## 6. Example records

Illustrative data (IDs abbreviated):

| Table | Example |
|---|---|
| User | `u1`, `sam@example.edu`, verified, display `Sam` |
| Capsule | `c1`, creator `u1`, collective, published `2026-11-01T10:00Z`, deadline `2026-12-01T10:00Z`, unlock `2027-06-01T10:00Z` |
| Membership | `(c1,u1)`, creator, joined at publish; `(c1,u2)`, participant, joined `2026-11-04T08:00Z` |
| Invitation | `c1`, target `friend@example.edu`, pending, digest only, expires `2026-11-30T10:00Z` |
| Contribution | membership `(c1,u2)`, submitted `2026-11-15T12:00Z`, letter text held private until reveal |
| Prediction | contribution `u2`'s, category `career`, expected by `2028-12-31` |
| Attachment | contribution `u2`'s, storage key random, image/jpeg detected, clean, 841221 bytes |
| Reflection | membership `(c1,u2)`, linked to prediction, created after unlock, private outcome `partly` |

At reveal, current members whose access remains active can see the eligible `u2` contribution because the contribution and membership timing qualify. The creator can manage `c1` during accepting but receives no `u2` payload. If `u2` withdrew before the deadline, eligibility fails; if `u2` withdrew after sealing, they lose their own future access while the frozen entry remains in the collective reveal for remaining active members. This last retention behavior is an explicit product assumption requiring approval before public launch.

## 7. Deletion and retention

Do not cascade-delete a user and silently destroy other participants' sealed capsule history. MVP account deletion should be mediated and documented: remove authentication access, preserve or anonymize authored group records under an approved policy, purge private files when required, and retain only minimal non-content activity records. The exact policy depends on deployment jurisdiction and must be resolved before production. Capsule cancellation before deadline should revoke invitations and initiate payload/file cleanup; storage deletion is asynchronous and idempotent because filesystem/object-store operations are not part of a database transaction.
