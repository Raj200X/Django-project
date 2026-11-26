# Domain Glossary

| Term | Definition |
|---|---|
| **Capsule** | A private container for memories with a creation identity, contribution deadline, and common reveal instant. |
| **Personal capsule** | A capsule with its creator as the only membership in MVP. |
| **Collaborative capsule** | A capsule with multiple accepted memberships and a shared reveal. |
| **Creator** | The user who owns capsule metadata and invitations. The creator is also a member and cannot inspect other sealed entries. |
| **Participant** | A user with an accepted active membership who may submit their own content. |
| **Membership** | The relationship between one user and one capsule, including role and join/withdraw/archive timestamps. It is the authorization anchor. |
| **Invitation** | A scoped, expiring, single-use offer to join a capsule. A pending invitation is not a membership. |
| **Contribution** | One member-owned aggregate payload for a capsule: letter, optional group note, attachments, and predictions. |
| **Sealed contribution** | A submitted contribution that has reached the deadline and cannot be ordinarily edited. It remains private to its author until reveal. |
| **Contribution deadline** | The instant at which invitations and contribution edits stop. At the exact instant, the capsule is sealed. |
| **Reveal / unlock instant** | The configured UTC instant from which active authorized members can read eligible contributions. Equality permits reveal. |
| **Reveal Engine** | The centralized server-side policy/service that calculates phase, membership authorization, and content eligibility for pages, writes, and downloads. |
| **Derived phase** | A value calculated from timestamps at request time: draft, accepting, sealed, or revealed. It is not duplicated as a mutable status column. |
| **Eligible contribution** | A submitted entry whose membership began by the contribution deadline and was not withdrawn by that deadline, with submission no later than the deadline. |
| **Collective reveal** | The query/render operation that makes the whole eligible set available together to an authorized active member after unlock. |
| **Archive** | A member-specific preference to move a revealed capsule out of their active list. It does not alter the capsule for others. |
| **Cancellation** | Explicit terminal state set by the creator while draft or accepting in MVP. It blocks future invitations, writes, and reveal. |
| **Prediction** | A structured statement preserved in a sealed contribution, with a category and optional expected date. |
| **Reflection** | A post-reveal, author-owned note and optional outcome linked to a prediction or capsule. Reflections are private in MVP. |
| **Memory timeline** | A chronological, member-scoped view of capsule milestones, reveal, the user's contributions, and reflections. |
| **Activity log** | Content-free record of meaningful events for chronology and operations. It must not contain private message bodies, tokens, or file URLs. |
| **Private storage key** | Random opaque identifier for a stored object. It reduces guessability but is not a permission check. |
| **Database time** | PostgreSQL's current time used to settle deadline-sensitive authorization and mutation decisions. |
| **UTC instant** | A globally unambiguous point in time stored in UTC; each user sees a localized display form. |
| **Outbox / delivery intent** | A persisted notification request committed with a domain transaction and delivered after commit; email failure does not undo membership or capsule changes. |
| **IDOR** | Insecure direct object reference: accessing another object's data by changing a URL/form identifier without authorization. |
| **Break-glass access** | Exceptional, audited infrastructure operation outside ordinary application permissions; not a normal staff content-view feature. |
