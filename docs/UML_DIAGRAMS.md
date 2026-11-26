# UML Diagrams

These diagrams describe the proposed MVP and align with [DATABASE_DESIGN.md](DATABASE_DESIGN.md), [SYSTEM_DESIGN.md](SYSTEM_DESIGN.md), and [API_AND_ROUTE_DESIGN.md](API_AND_ROUTE_DESIGN.md). Mermaid source is kept editable in this document.

## 1. Use case diagram

Mermaid does not currently have a dedicated UML use-case syntax. This flowchart uses actor boxes and oval use-case nodes with explicit system boundary.

```mermaid
flowchart LR
    Guest[Guest]
    User[Registered user]
    Creator[Capsule creator]
    Participant[Capsule participant]
    Admin[Administrator]
    subgraph TC["TimeCapsule"]
        UC1([Register / log in])
        UC2([Manage profile])
        UC3([Create and publish capsule])
        UC4([Manage invitations])
        UC5([Accept invitation])
        UC6([Submit own contribution])
        UC7([View locked countdown])
        UC8([Reveal eligible contributions])
        UC9([Record prediction])
        UC10([Add private reflection])
        UC11([View memory timeline])
        UC12([Manage operational account metadata])
    end
    Guest --> UC1
    Guest --> UC5
    User --> UC2
    User --> UC3
    User --> UC11
    Creator --> UC4
    Creator --> UC6
    Creator --> UC7
    Creator --> UC8
    Creator --> UC9
    Creator --> UC10
    Participant --> UC6
    Participant --> UC7
    Participant --> UC8
    Participant --> UC9
    Participant --> UC10
    Admin --> UC12
```

The creator is also a member, so both creator and participant have own-contribution and reveal use cases. Only a capsule creator manages that capsule's invitations. The administrator use case intentionally excludes reading contribution content.

## 2. Class diagram

```mermaid
classDiagram
    class User {
      +UUID id
      +string email
      +string password_hash
      +string display_name
      +datetime email_verified_at
    }
    class UserProfile {
      +UUID user_id
      +string timezone
      +bool email_notifications
    }
    class Capsule {
      +UUID id
      +string kind
      +string title
      +datetime published_at
      +datetime contribution_deadline
      +datetime unlock_at
      +datetime cancelled_at
      +phase(now) Phase
    }
    class CapsuleMembership {
      +UUID id
      +string role
      +datetime joined_at
      +datetime withdrawn_at
      +datetime archived_at
    }
    class CapsuleInvitation {
      +UUID id
      +string invited_email
      +string token_digest
      +string status
      +datetime expires_at
    }
    class CapsuleContribution {
      +UUID id
      +string state
      +text letter_text
      +text group_message
      +datetime submitted_at
    }
    class CapsuleAttachment {
      +UUID id
      +string storage_key
      +string detected_mime_type
      +bigint byte_size
      +string scan_state
    }
    class Prediction {
      +UUID id
      +text statement
      +string category
      +date expected_by_date
    }
    class Reflection {
      +UUID id
      +string outcome
      +text body
      +datetime created_at
    }
    class Notification {
      +UUID id
      +string kind
      +string dedupe_key
      +datetime read_at
    }
    class ActivityLog {
      +bigint id
      +string event_type
      +datetime occurred_at
      +json metadata
    }
    class RevealEngine {
      +phase(capsule, now) Phase
      +authorize(user, capsule, action, now) Decision
      +eligible_contributions(capsule, now) QuerySet
    }
    User "1" --> "1" UserProfile : preferences
    User "1" --> "0..*" Capsule : creates
    User "1" --> "0..*" CapsuleMembership : joins
    Capsule "1" --> "1..*" CapsuleMembership : contains
    Capsule "1" --> "0..*" CapsuleInvitation : invites
    User "1" --> "0..*" CapsuleInvitation : sends
    CapsuleMembership "1" --> "0..1" CapsuleContribution : owns
    CapsuleContribution "1" --> "0..*" CapsuleAttachment : has
    CapsuleContribution "1" --> "0..*" Prediction : preserves
    CapsuleMembership "1" --> "0..*" Reflection : writes
    Prediction "0..1" --> "0..*" Reflection : revisited by
    User "1" --> "0..*" Notification : receives
    User "0..1" --> "0..*" ActivityLog : acts
    Capsule "0..1" --> "0..*" ActivityLog : records
    RevealEngine ..> Capsule : evaluates
    RevealEngine ..> CapsuleMembership : authorizes
```

The class diagram is conceptual. Django's built-in auth/session classes are omitted. `RevealEngine` is a service, not a table. `phase(now)` does not persist a duplicate status column. `Reflection` is authored through its membership, not assigned an arbitrary user ID.

## 3. Activity diagram — Capsule creation

```mermaid
flowchart TD
    Start([Start]) --> Auth{Authenticated and verified?}
    Auth -- No --> Login[Show login / verification path]
    Login --> End([End])
    Auth -- Yes --> Form[Enter kind, title, timezone and dates]
    Form --> Validate{Title and date order valid?}
    Validate -- No --> Errors[Show field errors]
    Errors --> Form
    Validate -- Yes --> Save[Create draft and creator membership atomically]
    Save --> Publish{Publish now?}
    Publish -- No --> Draft[Show private draft details]
    Draft --> End
    Publish -- Yes --> CheckNow{Deadline and unlock are still future?}
    CheckNow -- No --> Conflict[Ask creator to revise dates]
    Conflict --> Form
    CheckNow -- Yes --> SetPublished[Set published_at and record event]
    SetPublished --> Accepting[Show accepting capsule]
    Accepting --> End
```

Date ordering is checked both when saving and again when publishing. Creating a draft does not create invitations or expose it to other users.

## 4. Activity diagram — Collaborative contribution

```mermaid
flowchart TD
    Start([Start]) --> SignIn{Authenticated?}
    SignIn -- No --> Auth[Sign in and verify account]
    Auth --> Member
    SignIn -- Yes --> Member{Active membership?}
    Member -- No --> Deny[Return safe not-found / denied page]
    Deny --> End([End])
    Member -- Yes --> Phase{Server phase is accepting?}
    Phase -- No --> Locked[Show sealed or revealed state; reject edit]
    Locked --> End
    Phase -- Yes --> Edit[Edit own letter, group note, predictions, files]
    Edit --> Validate{Content and files valid?}
    Validate -- No --> Errors[Show errors without saving partial data]
    Errors --> Edit
    Validate -- Yes --> Lock[Lock capsule row and recheck DB time]
    Lock --> Boundary{DB time before deadline?}
    Boundary -- No --> Sealed[Reject; show sealed message]
    Sealed --> End
    Boundary -- Yes --> Save[Save own contribution and child rows]
    Save --> Event[Record content-free activity event]
    Event --> Done[Show author-only confirmation]
    Done --> End
```

An upload that fails storage or database validation is rolled back/compensated. The author receives a confirmation; other members never receive a contribution preview.

## 5. Sequence diagram — Invitation acceptance

```mermaid
sequenceDiagram
    actor Invitee
    participant Browser
    participant Django as Django view
    participant Service as InvitationService
    participant Policy as RevealEngine
    participant DB as PostgreSQL
    Invitee->>Browser: Open invitation link
    Browser->>Django: GET token
    Django->>Service: Resolve token digest and safe preview
    Service->>DB: Find pending invitation by digest
    DB-->>Service: Invite, capsule and expiry
    Service-->>Django: Safe invitation metadata
    Django-->>Browser: Sign-in/accept page (no capsule payload)
    Invitee->>Browser: Sign in and confirm
    Browser->>Django: POST accept + CSRF token
    Django->>Service: accept(user, raw_token)
    Service->>DB: BEGIN; lock invite and capsule
    Service->>Policy: Check accepting phase and invitee identity
    Policy->>DB: Read authoritative time/membership
    DB-->>Policy: Current state
    Policy-->>Service: Allow or deny
    alt valid and unused
        Service->>DB: Create unique membership; mark accepted; write event
        Service->>DB: COMMIT
        Service-->>Django: Accepted membership
        Django-->>Browser: Redirect to capsule member view
    else expired, replayed, wrong email, or sealed
        Service->>DB: ROLLBACK / no membership
        Service-->>Django: Safe rejection reason
        Django-->>Browser: Invitation unavailable page
    end
```

The token only proves access to the invitation flow; it does not itself grant membership until account identity and phase checks pass in the acceptance transaction.

## 6. Sequence diagram — Capsule unlocking

```mermaid
sequenceDiagram
    actor Member
    participant Browser
    participant View as Capsule view
    participant Engine as RevealEngine
    participant DB as PostgreSQL
    Member->>Browser: Open capsule
    Browser->>View: GET capsule ID
    View->>DB: Resolve capsule through active membership
    DB-->>View: Capsule and membership
    View->>Engine: authorize(member, view_reveal)
    Engine->>DB: Read DB time, unlock_at, cancellation, eligibility
    DB-->>Engine: Current timestamps and membership state
    alt before unlock
        Engine-->>View: Deny reveal; allow own locked page only
        View-->>Browser: Countdown screen; no other payload rows loaded
    else at/after unlock and authorized
        Engine-->>View: Allow
        View->>DB: Query all eligible contributions in stable order
        DB-->>View: Authorized payload set
        View-->>Browser: Collective reveal page
    else nonmember, withdrawn or canceled
        Engine-->>View: Deny
        View-->>Browser: Safe denied/not-found response
    end
```

No scheduler or client countdown changes the authorization result. Every page load rechecks the current server/database time.

## 7. Sequence diagram — Protected attachment access

```mermaid
sequenceDiagram
    actor User
    participant Browser
    participant View as Attachment view
    participant Engine as RevealEngine
    participant DB as PostgreSQL
    participant Store as Private storage
    User->>Browser: Request attachment ID
    Browser->>View: GET /attachments/{id}/download
    View->>DB: Resolve attachment → contribution → membership → capsule
    DB-->>View: Ownership chain and metadata
    View->>Engine: authorize(download_attachment)
    Engine->>DB: Check active membership, phase and contribution eligibility
    DB-->>Engine: Decision inputs
    alt permitted
        Engine-->>View: Allow
        View->>Store: Read opaque storage key
        Store-->>View: File bytes
        View-->>Browser: Safe private download response
    else denied or missing
        Engine-->>View: Deny
        View-->>Browser: 404/403 with no file bytes or existence detail
    end
```

Static media serving must not bypass this route. If a production object store is used, private signed URLs must be short-lived and minted only after this authorization check; MVP can stream through Django.

## 8. State diagram — Capsule lifecycle

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> Accepting: publish / published_at set
    Draft --> Cancelled: creator cancels
    Accepting --> Sealed: now >= contribution_deadline
    Accepting --> Cancelled: creator cancels before deadline
    Sealed --> Revealed: now >= unlock_at
    Revealed --> [*]
    Cancelled --> [*]
    note right of Draft
      published_at is null
    end note
    note right of Accepting
      published_at <= now < contribution_deadline
      Invite and contribution writes allowed
    end note
    note right of Sealed
      contribution_deadline <= now < unlock_at
      Payload immutable; content remains private
    end note
    note right of Revealed
      now >= unlock_at
      Eligible active members can read together
    end note
```

`Archived` is deliberately absent from this capsule state machine: it is a per-membership personal view preference and does not change anyone else's capsule. Cancellation is explicit and allowed only before sealing in the MVP. The lifecycle phase itself is derived from the UTC clock and timestamps, not persisted as a mutable phase field.
