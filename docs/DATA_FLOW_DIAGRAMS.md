# Data Flow Diagrams

## Notation

Mermaid does not provide formal DFD symbols, so these diagrams use a consistent shape convention: **external entities** are rectangles, **processes** are rounded rectangles, and **data stores** are cylinders. Labeled arrows describe named data flows. The labels “E”, “P”, and “D” in node text identify the conventional DFD role. Diagrams are logical data movement, not deployment topology.

## DFD Level 0 — Context

```mermaid
flowchart LR
    user["E1 User / invitee"]
    admin["E2 Administrator"]
    mail["E3 Email service"]
    storage["E4 Private file storage"]
    system("P0 TimeCapsule system")
    user -->|credentials, capsule forms, invitation response, contribution, reflection, file request| system
    system -->|pages, access decision, reveal, notifications, protected file response| user
    admin -->|account and operational administration| system
    system -->|sanitized operational status| admin
    system -->|verification, invitation and notification message| mail
    mail -->|delivery status or failure| system
    system -->|opaque file write/read/delete| storage
    storage -->|file bytes or storage error| system
```

**Explanation:** Users and administrators interact with the application. TimeCapsule sends messages through an email boundary and stores/retrieves file bytes from private storage. PostgreSQL is inside the system boundary at Level 0 and is decomposed below. Email and storage never make authorization decisions.

## DFD Level 1 — Major processes and stores

```mermaid
flowchart LR
    U["E1 User"]
    A["E2 Administrator"]
    M["E3 Email service"]
    F["E4 Private file storage"]
    P1("P1 Authentication and profile management")
    P2("P2 Capsule management")
    P3("P3 Invitation management")
    P4("P4 Contribution management")
    P5("P5 Time-based access control / Reveal Engine")
    P6("P6 Notification management")
    P7("P7 Prediction and reflection management")
    D1[("D1 Users and profiles")]
    D2[("D2 Capsules and memberships")]
    D3[("D3 Invitations")]
    D4[("D4 Contributions, predictions, attachments metadata")]
    D5[("D5 Reflections")]
    D6[("D6 Notifications and activity log")]
    U -->|registration, login, profile changes| P1
    P1 <--> D1
    P1 -->|authenticated identity| P2
    U -->|capsule details, dates, publish/cancel| P2
    P2 <--> D2
    P2 -->|membership-scoped request| P5
    U -->|invite target, accept/decline| P3
    P3 <--> D3
    P3 <--> D2
    P3 -->|delivery intent| P6
    P6 <--> D6
    P6 -->|email message| M
    M -->|delivery result| P6
    U -->|own contribution and file upload| P4
    P4 <--> D4
    P4 -->|private file bytes| F
    P5 -->|phase, action and membership decision| P4
    P5 -->|authorized reveal query| D2
    P5 -->|authorized payload query| D4
    P5 -->|allow/deny result| U
    U -->|prediction outcome and reflection| P7
    P7 <--> D5
    P7 -->|verify original prediction| D4
    P7 -->|timeline event| D6
    A -->|account and operational metadata actions| P1
    A -->|safe operational status request| P2
    P2 -->|allowlisted activity event| D6
```

**Explanation:** Authentication establishes identity; membership and invite processes establish relationships. Contribution writes consult the Reveal Engine, which reads timestamps and membership before authorizing the data operation. Notification records are separate from outbound mail. Predictions live with the sealed contribution; reflections live separately and link back to a prediction. The administrator flow does not read private payload stores.

## DFD Level 2 — Creating a capsule

```mermaid
flowchart LR
    U["E1 Authenticated creator"]
    P21("P2.1 Validate capsule fields and date order")
    P22("P2.2 Create draft and creator membership")
    P23("P2.3 Publish under transaction")
    D2[("D2 Capsules and memberships")]
    D6[("D6 Activity log")]
    U -->|kind, title, dates, display timezone| P21
    P21 -->|valid normalized fields| P22
    P21 -->|field errors| U
    P22 -->|draft and creator relationship| D2
    U -->|publish command| P23
    P23 -->|lock, verify state and authoritative time| D2
    P23 -->|published event| D6
    P23 -->|accepting page or conflict error| U
```

**Explanation:** Draft creation and creator membership are atomic. Publish re-reads state and time while locked; if dates or phase have become invalid, it returns an error without partial publication.

## DFD Level 2 — Inviting participants

```mermaid
flowchart LR
    C["E1 Capsule creator"]
    I["E2 Invitee"]
    P31("P3.1 Check creator membership and accepting phase")
    P32("P3.2 Normalize address and issue random token")
    P33("P3.3 Verify token, expiry and account email")
    P34("P3.4 Accept once and create membership")
    D2[("D2 Capsules and memberships")]
    D3[("D3 Invitation digest and state")]
    Mail["E3 Email service"]
    C -->|target email and capsule| P31
    P31 -->|authorized invite request| P32
    P31 -->|deny after deadline or wrong role| C
    P32 -->|digest, expiry, pending state| D3
    P32 -->|raw token in message only| Mail
    Mail -->|invitation link| I
    I -->|authenticated accept and token| P33
    P33 -->|valid verified target| P34
    P33 -->|expired, replayed, wrong email| I
    P34 -->|lock and accepting recheck| D2
    P34 -->|accepted terminal state| D3
    P34 -->|membership confirmation| I
```

**Explanation:** The raw token is transient and sent once; only its digest is stored. Acceptance requires the verified target account and a second accepting-phase check. A database uniqueness rule protects against replay/concurrent duplicate acceptance.

## DFD Level 2 — Submitting contributions

```mermaid
flowchart LR
    U["E1 Capsule participant"]
    P41("P4.1 Authenticate and resolve active membership")
    P42("P4.2 Reveal Engine checks own-write permission and DB time")
    P43("P4.3 Validate text, predictions and file bytes")
    P44("P4.4 Save contribution rows transactionally")
    D2[("D2 Capsules and memberships")]
    D4[("D4 Contributions, predictions, attachment metadata")]
    F["E2 Private file storage"]
    D6[("D6 Activity log")]
    U -->|form fields and upload bytes| P41
    P41 -->|membership identity| P42
    P42 -->|allow before deadline| P43
    P42 -->|deny after deadline, withdrawal or foreign ID| U
    P42 -->|capsule/member timestamps| D2
    P43 -->|validated content| P44
    P43 -->|validation error| U
    P44 -->|contribution, prediction, file metadata| D4
    P44 -->|opaque file bytes| F
    P44 -->|content-free submitted event| D6
    P44 -->|author-only confirmation| U
```

**Explanation:** The participant cannot choose another member's ownership ID. The service derives ownership from the authenticated membership. Database constraints and triggers backstop validation; file storage is private and is cleaned up if the relational transaction fails.

## DFD Level 2 — Sealing at deadline

```mermaid
flowchart LR
    U["E1 Participant or creator"]
    P51("P5.1 Receive mutation or phase request")
    P52("P5.2 Read DB time and lock capsule for mutation")
    P53("P5.3 Deny payload mutation at/after deadline")
    P54("P5.4 Derive sealed phase and eligible set")
    D2[("D2 Capsule and membership timestamps")]
    D4[("D4 Sealed payload rows")]
    D6[("D6 Content-free lifecycle event")]
    U -->|edit or status request| P51
    P51 -->|capsule and membership| P52
    P52 <--> D2
    P52 -->|before deadline| D4
    P52 -->|deadline reached| P53
    P53 -->|reject write| U
    P52 -->|status read| P54
    D2 -->|join and withdrawal timestamps| P54
    D4 -->|submission timestamps and state| P54
    P54 -->|sealed phase for response| U
    P54 -->|optional first-observed event| D6
```

**Explanation:** No job flips an `is_sealed` bit. Time crossing the deadline makes the phase sealed and the database trigger rejects late writes. An event may be recorded once for observability, but it is not the gate.

## DFD Level 2 — Unlocking and collective reveal

```mermaid
flowchart LR
    U["E1 Capsule member"]
    P61("P6.1 Resolve capsule and active membership")
    P62("P6.2 Check unlock instant and cancellation")
    P63("P6.3 Select every eligible submitted contribution")
    P64("P6.4 Render collective reveal")
    D2[("D2 Capsule and membership timestamps")]
    D4[("D4 Contributions, predictions and attachments")]
    D6[("D6 Reveal notification / event")]
    U -->|capsule request| P61
    P61 -->|membership check| D2
    P61 -->|authorized relationship| P62
    P61 -->|nonmember or withdrawn| U
    P62 -->|server time and unlock_at| D2
    P62 -->|not yet unlocked| U
    P62 -->|revealed and not canceled| P63
    P63 -->|eligibility conditions| D2
    P63 -->|eligible payload set| D4
    P63 -->|stable ordered result| P64
    P64 -->|reveal page| U
    P64 -->|content-free availability event| D6
```

**Explanation:** All eligible data is selected in one authorized request after unlock; users do not expose entries one at a time as background tasks run. “Reveal event” logging and notification delivery are secondary to the server-time policy.

## DFD Level 2 — Accessing protected content and attachments

```mermaid
flowchart LR
    U["E1 Authenticated user"]
    P71("P7.1 Resolve requested contribution or attachment")
    P72("P7.2 Resolve capsule and membership")
    P73("P7.3 Reveal Engine evaluates action, time and eligibility")
    P74("P7.4 Return permitted content or file")
    D2[("D2 Capsules and memberships")]
    D4[("D4 Payload and attachment metadata")]
    F["E2 Private file storage"]
    U -->|opaque object ID request| P71
    P71 -->|owning contribution reference| D4
    P71 -->|parent capsule path| P72
    P72 -->|membership and dates| D2
    P72 -->|authorization context| P73
    P73 -->|allowed| P74
    P73 -->|denied without existence disclosure| U
    P74 -->|authorized body or storage key| D4
    P74 -->|file bytes when download allowed| F
    P74 -->|safe page/download response| U
```

**Explanation:** The requested ID is only a lookup key, never proof of permission. The policy checks the owning capsule and member before returning body fields or reading file bytes. An outsider receives a non-revealing denial even when an ID is valid.
