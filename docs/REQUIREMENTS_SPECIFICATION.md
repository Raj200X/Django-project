# Software Requirements Specification

## 1. Purpose and scope

This SRS defines observable requirements for the TimeCapsule MVP described in [PROJECT_BLUEPRINT.md](PROJECT_BLUEPRINT.md). It is intended to guide implementation and acceptance testing. “Must” denotes MVP behavior. Items marked **Future** are not MVP commitments.

## 2. System context and actors

| Actor / role | Capabilities and limits |
|---|---|
| Guest | View public landing/help pages; register; log in; open an invitation landing page with only minimal capsule metadata. Cannot read capsule content. |
| Registered User | Manage own profile, create personal capsules, accept valid invitations, manage own contributions, view own timeline and notifications. |
| Capsule Creator | A registered user with the creator membership for a capsule. Manages permitted capsule metadata and invitations while accepting. Has no pre-reveal access to other members' payloads. |
| Capsule Participant | A registered user with an active non-creator membership. Can manage own contribution before the deadline and read the collection after reveal while membership remains active. |
| Administrator | Django staff operator for account and operational metadata. Does not receive a product-level exception to sealed-content policy; content inspection is excluded from admin screens and support workflows. |

These are relationship roles, not mutually exclusive account types. A user can be a creator in one capsule, participant in another, and ordinary registered user elsewhere. The creator is also a capsule member. Guests are not database memberships.

## 3. Assumptions and business rules

- Capsules are private. Only the creator and accepted active members can see capsule-level details; a pending invitee sees only invitation-safe data.
- All stored instants are timezone-aware UTC. Display timezone comes from the user's IANA timezone preference; capsule display timezone may be retained as the creator's chosen presentation zone.
- `published_at < contribution_deadline < unlock_at`. The service validates these inequalities at publish/update time.
- At exact `contribution_deadline`, submissions are sealed. At exact `unlock_at`, eligible members may reveal.
- An eligible collective contribution is submitted by a member no later than the deadline, whose membership began by the deadline and was not withdrawn by the deadline. Once sealed, the eligibility facts are immutable.
- Personal archiving is per membership, not a global capsule transition.
- There is no public link that bypasses login, no end-to-end encryption claim, and no AI prediction engine.
- “Admin” means application staff. A database or host operator has infrastructure privilege outside the product authorization boundary; access should be tightly controlled and audited operationally.

## 4. Functional requirements

### Accounts and profiles

| ID | Requirement | Acceptance criteria |
|---|---|---|
| FR-ACT-01 | The system shall allow a guest to register with a unique normalized email and a securely stored password. | Duplicate email is rejected case-insensitively; password is never stored or returned in plain text. |
| FR-ACT-02 | The system shall support login, logout, password reset, and verified email status using Django authentication primitives. | Authenticated routes redirect or return 403 appropriately; reset tokens expire and are single-use per Django's mechanism. |
| FR-ACT-03 | A user shall edit display name, timezone, and notification preferences. | Invalid timezone is rejected; timestamps render in the chosen zone. |
| FR-ACT-04 | A user shall request account deletion/export according to a documented retention policy. | **MVP:** provide an explicit support/contact path and do not silently cascade sealed group data. Full self-service erasure is a release decision. |

### Capsules and lifecycle

| ID | Requirement | Acceptance criteria |
|---|---|---|
| FR-CAP-01 | An authenticated user shall create a personal or collaborative draft with title and dates. | The creator membership is created atomically; invalid date ordering prevents save/publish. |
| FR-CAP-02 | A creator shall publish a draft and begin the accepting phase. | `published_at` is set once; the phase resolves to accepting while before the deadline; initial in-app event is recorded once. |
| FR-CAP-03 | A creator shall edit allowed metadata while the capsule is draft or accepting. | Dates remain valid; reducing a deadline to a time already passed cannot reopen submissions. Changing unlock after any submission is disallowed in MVP. |
| FR-CAP-04 | The system shall derive phase as draft, accepting, sealed, or revealed from publication and deadline timestamps. | No independent phase column is required; exact-boundary tests follow §10. |
| FR-CAP-05 | A creator shall cancel only a draft or accepting capsule. | Cancel blocks further invitations/contributions and access to payloads; cancellation is recorded. Cancellation after sealing is rejected in MVP. |
| FR-CAP-06 | A member shall archive a revealed capsule for their own account. | Archiving sets membership `archived_at`; it does not affect other members. |
| FR-CAP-07 | The system shall expose a countdown as presentation only. | Changing the client clock/countdown does not alter server access decisions. |

### Invitations and membership

| ID | Requirement | Acceptance criteria |
|---|---|---|
| FR-INV-01 | A creator shall invite a normalized email while a capsule is accepting. | Invite token has at least 256 bits of randomness, only a digest is stored, and expiry is enforced. |
| FR-INV-02 | A user shall accept an unexpired, unrecalled invitation after authenticating and verifying the invited address. | Acceptance and membership creation occur atomically; replay does not create duplicate membership. |
| FR-INV-03 | Invitees shall be able to decline; the creator shall revoke a pending invitation. | State transitions are recorded; a declined/revoked/expired token cannot be accepted. |
| FR-INV-04 | The system shall reject new invitations at or after the contribution deadline. | Creator sees a clear “sealed” state; no late member can join the collective reveal. |
| FR-INV-05 | The system shall allow a participant to withdraw membership before the deadline. | Withdrawn membership cannot contribute and its contribution is ineligible for reveal; the event is logged without payload. |

### Contributions, predictions, attachments

| ID | Requirement | Acceptance criteria |
|---|---|---|
| FR-MEM-01 | Each membership shall own at most one aggregate contribution per capsule. | Unique constraint on contribution membership enforces cardinality. |
| FR-MEM-02 | A participant shall create and revise their own private contribution only while accepting. | Every mutation checks membership ownership, capsule phase, and DB current time in the service layer. |
| FR-MEM-03 | Before reveal, users shall not read other members' contribution text, predictions, or attachment metadata/content; this includes creators and staff-facing UI. | Unauthorized page/API/download requests return 404 or 403 without leaking payload fields. |
| FR-MEM-04 | At the contribution deadline, the system shall freeze contribution, prediction, and attachment records. | Late application writes fail; PostgreSQL trigger protection rejects direct update/delete of sealed payload rows. |
| FR-MEM-05 | Users shall upload allowed image/document files subject to configured size and count limits. | Extension, MIME, and file signature are checked; unsafe or oversized uploads are rejected; random storage key is used. |
| FR-MEM-06 | A member shall download an attachment only if the associated capsule and contribution policy authorize it. | Storage is not publicly addressable; direct guessed URLs cannot bypass the protected download view. |
| FR-MEM-07 | A participant shall associate structured predictions with their contribution, including statement, category, and expected outcome date. | Prediction author is inherited from its contribution; users cannot reassign ownership. |

### Reveal, reflections, timeline, notification

| ID | Requirement | Acceptance criteria |
|---|---|---|
| FR-REV-01 | The Reveal Engine shall decide all pre-/post-reveal access from server time, capsule timestamps, membership, cancellation, and contribution eligibility. | Page, related-object, and file paths call the same policy/service; no scheduler grants access. |
| FR-REV-02 | At or after `unlock_at`, an active eligible member shall see all eligible contributions together. | Query filters and authorization are applied before serialization/render; membership roster is not used as a content authorization substitute. |
| FR-REV-03 | The reveal page shall show capsule identity, creation date, unlock context, and eligible contributions in a stable chronological order. | Order uses submitted timestamp then stable primary key; missing optional media does not break reveal. |
| FR-REF-01 | After reveal, a member shall create a private reflection, optionally linked to one prediction. | Linked prediction must belong to the same member and capsule; pre-reveal creation is rejected. |
| FR-REF-02 | A user shall mark a prediction outcome as achieved, partly achieved, not yet, changed, or unknown and add notes. | Original prediction stays immutable after sealing; outcome/reflection is separate and editable only by its author. |
| FR-TIM-01 | The user shall see a chronological timeline of their capsule milestones, contributions, reveal dates, and reflections. | Query is membership-scoped; timeline excludes private text of other members before reveal. |
| FR-NOT-01 | The system shall record in-app notifications for invitation and relevant capsule milestones. | Dedupe key prevents duplicate notification records for the same user/event. |
| FR-NOT-02 | The system may send verification, invitation, and reminder email using Django's email backend. | Email failure is logged/retryable and never changes authorization or membership state. |

### Administration

| ID | Requirement | Acceptance criteria |
|---|---|---|
| FR-ADM-01 | Staff shall manage accounts and inspect operational metadata needed for support. | Admin lists exclude contribution bodies, prediction statements, reflection text, tokens, and attachment URLs. |
| FR-ADM-02 | Staff shall not gain ordinary product access to sealed content by changing an admin URL or object ID. | Protected content views require membership policy even for staff; exceptional infrastructure access is outside the app and separately controlled. |

## 5. Non-functional requirements

| ID | Requirement | Measure / evidence |
|---|---|---|
| NFR-SEC-01 | Deny by default and enforce object-level authorization for every capsule-related read/write. | Authorization test matrix covers owner, creator, participant, invitee, outsider, and staff. |
| NFR-SEC-02 | Use Django CSRF middleware, escaped template output, ORM parameterization, and password hashers. | Security review and tests; no raw interpolated SQL or unescaped user HTML. |
| NFR-SEC-03 | Keep uploaded files private and validate content/type/size. | Files are outside public static root; downloads use a policy-checking view. |
| NFR-SEC-04 | Protect invitation tokens. | Store digest only; token is high entropy, scoped to one capsule/email, single-use, and expires. |
| NFR-TIME-01 | Use aware UTC persistence and server/database-time comparisons. | Boundary and timezone tests; frontend clock cannot unlock content. |
| NFR-INT-01 | Preserve ownership and uniqueness invariants in the database. | FK, unique, check, and partial indexes documented in schema. |
| NFR-INT-02 | Prevent racing contribution writes against sealing. | Transaction/row-lock service checks plus PostgreSQL trigger; concurrency test uses deadline boundary. |
| NFR-UX-01 | Support keyboard access, semantic structure, contrast, focus indication, and reduced motion. | Manual responsive/accessibility review and automated checks where available. |
| NFR-UX-02 | Work on mobile, tablet, and desktop without horizontal overflow in core flows. | Viewports: 360, 768, 1024, and 1440 CSS px. |
| NFR-PERF-01 | Paginate capsule/timeline lists and avoid N+1 queries. | Query review; target p95 < 500 ms for ordinary page requests on the demo dataset (excluding email/file transfer). |
| NFR-OPS-01 | Support backup and restore for PostgreSQL and private media. | Documented deployment backup/recovery procedure before real-user launch. |
| NFR-MNT-01 | Keep views thin and business rules in domain services/policies. | Code review checks service ownership and module boundaries. |

## 6. Use cases

### UC-01 Create and publish a collaborative capsule

- **Primary actor:** Registered User / Capsule Creator.
- **Preconditions:** Authenticated and verified; dates are valid; creator is not rate-limited.
- **Main success:** Enter capsule identity and dates → save draft → publish → creator membership and activity event are committed → accepting view appears.
- **Alternative:** Save without publishing; remain draft and private to creator.
- **Errors:** Invalid date order, missing title, duplicate/invalid attachment, database failure; no partial publish or duplicate membership.
- **Postconditions:** Published capsule has one creator membership and deterministic deadlines.

### UC-02 Invite and accept a participant

- **Primary actors:** Creator and invited user.
- **Preconditions:** Capsule is accepting; invitee email is verified on the accepting account.
- **Main success:** Creator submits invite → token digest and pending invitation stored → email sent → invitee logs in → server verifies token/expiry/email → atomic invitation acceptance plus membership insert.
- **Alternatives:** Invitee declines; creator revokes; email arrives after expiry; already-member email gets an idempotent response.
- **Errors:** Invalid token, wrong account, expired invitation, capsule sealed, duplicate membership. No membership is created.
- **Postconditions:** Exactly one active membership exists on success; raw token is not persisted.

### UC-03 Submit a sealed contribution

- **Primary actor:** Capsule Participant.
- **Preconditions:** Authenticated active member; accepting phase; before deadline.
- **Main success:** Edit private text, predictions, and attachments → validate → transaction locks capsule/member → read authoritative current time → save payload and audit event → confirmation is returned only to author.
- **Alternatives:** Save draft repeatedly; replace/remove own attachment before deadline; submit no optional prediction.
- **Errors:** Deadline passed, membership withdrawn, foreign object ID, unsafe file, storage failure, stale form. Transaction leaves no partial database state.
- **Postconditions:** Author can see own content; other members and creator cannot.

### UC-04 Reveal and reflect

- **Primary actor:** Active Capsule Participant.
- **Preconditions:** Current server time is at or after unlock; member is authorized.
- **Main success:** Open capsule → Reveal Engine allows collection read → eligible contributions are queried → reveal page presents chronology → member records private prediction outcome/reflection.
- **Alternatives:** Capsule has no submitted contributions; member has no eligible entry; prediction is “not yet” or “changed.”
- **Errors:** Outsider, withdrawn member, cancelled capsule, wrong ID, attachment not associated with the capsule. No payload is returned.
- **Postconditions:** Reveal itself is derived and available on every eligible request; reflection is owned by its author.

## 7. Permission matrix

| Resource/action | Guest | Owner/creator before reveal | Other active member before reveal | Active member after reveal | Withdrawn member | Staff UI |
|---|---:|---:|---:|---:|---:|---:|
| Landing/public help | Read | Read | Read | Read | Read | Read |
| Capsule metadata | No (except invitation-safe preview) | Read/manage permitted fields | Read basic member-facing fields | Read | No | Operational metadata only |
| Own contribution | No | Read/edit own until deadline | Read/edit own until deadline | Read own | No | No content |
| Another contribution | No | No | No | Read if eligible | No | No content |
| Protected attachment | No | Own only until deadline | Own only until deadline | Eligible collection files | No | No content |
| Invitation management | No | Manage while accepting | No | No | No | Operational status only |
| Reflection | No | Own, after reveal | Own, after reveal | Own | No | No content |
| Archive capsule | No | Own membership after reveal | Own membership after reveal | Own membership | No | No |

## 8. Acceptance criteria summary

The MVP is acceptable when the use cases above succeed; all FRs marked MVP have an implemented observable behavior; access checks deny unauthorized direct URL, form, and attachment requests; the exact deadline/unlock boundary is tested with the authoritative clock; and the screens and responsive states in [UI_UX_DESIGN.md](UI_UX_DESIGN.md) are represented by actual templates before implementation is declared complete.

## 9. Traceability

See [TRACEABILITY_MATRIX.md](TRACEABILITY_MATRIX.md) for the requirement-to-module, phase, and test mapping.
