# Requirements Traceability Matrix

This matrix links the SRS requirements to the owning module, roadmap phase, and verification cases. “Phase” refers to [IMPLEMENTATION_ROADMAP.md](IMPLEMENTATION_ROADMAP.md); test IDs refer to [TESTING_STRATEGY.md](TESTING_STRATEGY.md). Tests are planned, not implemented in this architecture phase.

## Functional requirements

| Requirement | Primary module(s) | Phase | Verification |
|---|---|---:|---|
| FR-ACT-01 — registration and unique normalized email | accounts | 1 | Unit/model, form tests; TC-24 as relevant to staff visibility |
| FR-ACT-02 — login, logout, reset, verification | accounts | 1 | Auth/view/token tests; rate-limit and session checks |
| FR-ACT-03 — profile, timezone, preferences | accounts | 1 | Profile form and timezone tests; TC-22 |
| FR-ACT-04 — deletion/export path and retention disclosure | accounts, core | 6 | Policy review; account deletion/retention integration test before launch |
| FR-CAP-01 — create personal/collective draft and creator membership | capsules | 2 | Model/service tests; creation flow; TC-11 |
| FR-CAP-02 — publish and accepting phase | capsules | 2 | Lifecycle/service tests; TC-11, TC-17 |
| FR-CAP-03 — metadata edits with invariant dates | capsules | 2 | Form/service tests; TC-18 |
| FR-CAP-04 — derive lifecycle phase | capsules | 2 | Phase unit tests; TC-11, TC-12, TC-13 |
| FR-CAP-05 — pre-seal cancellation | capsules, invitations | 2 / 4 | Transition/cascade-cleanup tests; TC-23 |
| FR-CAP-06 — per-member archive | capsules | 2 | Membership isolation tests |
| FR-CAP-07 — presentation-only countdown | core, capsules | 3 | Client clock/URL manipulation test; TC-04, TC-06 |
| FR-INV-01 — secure invitation creation | invitations | 4 | Token digest/expiry/rate-limit tests; TC-10 |
| FR-INV-02 — verified, atomic acceptance | invitations, capsules | 4 | Integration/concurrency tests; TC-07, TC-16 |
| FR-INV-03 — decline/revoke transitions | invitations | 4 | State transition and replay tests |
| FR-INV-04 — no invitation after deadline | invitations, capsules | 4 | Boundary test; TC-12 |
| FR-INV-05 — withdrawal before deadline | capsules, memories | 4 | Eligibility and revocation tests; TC-14, TC-15 |
| FR-MEM-01 — one contribution per membership | memories | 3 | Unique constraint/model test; TC-16/TC-17 where relevant |
| FR-MEM-02 — own contribution edits only while accepting | memories, capsules | 3 | View/service tests; TC-08, TC-17 |
| FR-MEM-03 — sealed payload privacy from other members/creator/staff UI | memories, capsules | 3 / 4 | Authorization/response leak tests; TC-02, TC-03, TC-09, TC-24 |
| FR-MEM-04 — freeze all payload child rows at deadline | memories | 3 | PostgreSQL trigger and race tests; TC-08, TC-17 |
| FR-MEM-05 — validated, limited uploads | memories, core | 3 | Upload signature/size/state tests; TC-21 |
| FR-MEM-06 — policy-protected file downloads | memories, capsules | 3 / 4 | Download/IDOR tests; TC-02, TC-05, TC-09, TC-21 |
| FR-MEM-07 — structured member-owned predictions | memories | 3 | Ownership/category/immutability tests |
| FR-REV-01 — shared server-side Reveal Engine | capsules, memories | 3 | Policy matrix and direct route tests; TC-02–TC-06, TC-09 |
| FR-REV-02 — one collective eligible set at unlock | capsules, memories | 4 | Eligibility, snapshot/order tests; TC-13, TC-15, TC-17 |
| FR-REV-03 — reveal identity/date/chronology | capsules, memories | 3 / 4 | Reveal UI and stable order tests; TC-26 |
| FR-REF-01 — private post-reveal reflection | memories | 5 | Reveal gate/owner tests; TC-19 |
| FR-REF-02 — outcome comparison without changing original | memories | 5 | Immutability and outcome validation tests |
| FR-TIM-01 — private chronological timeline | memories, capsules | 5 | Sort/pagination/privacy tests; TC-26 |
| FR-NOT-01 — deduplicated in-app events | notifications | 6 | Concurrent dedupe test; TC-10 |
| FR-NOT-02 — optional email delivery | notifications | 6 | In-memory mail/outbox success and failure; TC-20 |
| FR-ADM-01 — safe operational staff interface | core, accounts, notifications | 6 | Admin field/list/search review; TC-24 |
| FR-ADM-02 — staff has no implicit content bypass | capsules, memories | 3 / 4 | Staff authorization tests; TC-03, TC-24 |

## Non-functional requirements

| Requirement | Design/module responsibility | Phase | Verification |
|---|---|---:|---|
| NFR-SEC-01 — deny by default/object authorization | Reveal Engine, scoped queries | 3 / 4 | Permission matrix; TC-01–TC-05, TC-09 |
| NFR-SEC-02 — CSRF, XSS, SQL and password controls | accounts, core, all forms | 1 / 6 | CSRF/XSS/ORM/auth checks; TC-25 |
| NFR-SEC-03 — private validated files | memories/storage adapter | 3 | Upload and URL tests; TC-05, TC-21 |
| NFR-SEC-04 — invitation token safety | invitations | 4 | Expiry, replay, account-match, digest tests; TC-07, TC-16 |
| NFR-TIME-01 — aware UTC and authoritative time | core/time, capsules/policy | 2 / 3 | Boundary/timezone tests; TC-06, TC-12, TC-13, TC-22 |
| NFR-INT-01 — DB ownership/uniqueness integrity | all models/migrations | 2–5 | Constraint and migration tests; TC-16, TC-19 |
| NFR-INT-02 — race-safe sealing | memories/capsules/PostgreSQL triggers | 3 / 4 | Concurrent transaction and trigger tests; TC-08, TC-17 |
| NFR-UX-01 — keyboard, semantic HTML, contrast, reduced motion | templates/design system | 1 / 6 | Manual accessibility review and checks |
| NFR-UX-02 — responsive core flows | all template apps | 1 / 6 | 360/768/1024/1440 viewports and zoom |
| NFR-PERF-01 — pagination and bounded queries | capsules/memories query modules | 2 / 5 | Query-count review and demo dataset response measurement |
| NFR-OPS-01 — database/media backup and restore | deployment operations | 6 | Documented restore exercise before public use |
| NFR-MNT-01 — explicit service/policy boundaries | all apps | 1–6 | Code review and architecture conformance review |

## Use-case and screen coverage

| Use case | Routes / screens | Principal tests |
|---|---|---|
| UC-01 Create/publish | Create Capsule, Capsule Details; `/capsules/new/`, `/publish/` | date/order, atomic creator membership, stale publish |
| UC-02 Invite/accept | Invitation Page, details management; `/invitations/`, accept/decline/revoke | TC-07, TC-10, TC-16, TC-20 |
| UC-03 Submit contribution | Contribution Workbench; `/contribution/`, attachment download | TC-02, TC-03, TC-05, TC-08, TC-17, TC-21 |
| UC-04 Reveal/reflect | Locked, Countdown, Reveal, Prediction, Reflection, Timeline | TC-04, TC-06, TC-13–TC-15, TC-19, TC-26 |

## Traceability maintenance

Any requirement change should update its implementation owner, roadmap phase, route/screen if applicable, and one or more verification cases. A requirement is not considered delivered solely because a model field or page exists; its acceptance criteria and authorization behavior must be verified end to end.
