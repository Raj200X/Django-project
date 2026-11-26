# TimeCapsule Architecture Documentation

**Project:** TimeCapsule — *Write today. Discover tomorrow.*  
**Status:** Architecture approved; Django MVP implementation is underway in this repository.

## Read in this order

1. [Project Blueprint](PROJECT_BLUEPRINT.md) — product scope, MVP, assumptions, limitations, architecture review.
2. [Requirements Specification](REQUIREMENTS_SPECIFICATION.md) — testable functional/non-functional requirements, roles, use cases, permissions.
3. [System Design](SYSTEM_DESIGN.md) — modular architecture, request flows, Reveal Engine, sealing and notification approach.
4. [Database Design](DATABASE_DESIGN.md) — entities, attributes, constraints, indexes, ER diagram, retention considerations.
5. [Security and Privacy](SECURITY_AND_PRIVACY.md) — threat model, object authorization, time gates, files, tokens, operations.
6. [Data Flow Diagrams](DATA_FLOW_DIAGRAMS.md) — context, Level 1, and required Level 2 flows.
7. [UML Diagrams](UML_DIAGRAMS.md) — use cases, classes, activities, invitation/reveal/file sequences, lifecycle states.
8. [UI/UX Design](UI_UX_DESIGN.md) — design tokens, navigation, responsive behavior, 19 screen specifications, wireframes.
9. [API and Route Design](API_AND_ROUTE_DESIGN.md) — Django template route catalog and authorization rules.
10. [Testing Strategy](TESTING_STRATEGY.md) — test layers, required security cases, boundaries, and release gates.
11. [Implementation Roadmap](IMPLEMENTATION_ROADMAP.md) — staged MVP deliverables, app ownership, dependencies, and done criteria.
12. [Project Structure](PROJECT_STRUCTURE.md) — proposed Django layout and business-logic boundaries.
13. [Decision Log](DECISION_LOG.md) — rationale and open product/technical decisions.
14. [Glossary](GLOSSARY.md) — domain terms used consistently across the blueprint.
15. [Traceability Matrix](TRACEABILITY_MATRIX.md) — requirements mapped to modules, phases, and tests.

## Blueprint at a glance

- **Architecture:** Django modular monolith, Django Templates, PostgreSQL, private file storage, in-app notifications, and Django email backend.
- **Authorization:** a central Reveal Engine checks database/server time and current membership on every protected page and download.
- **Lifecycle:** draft, accepting, sealed, and revealed phases are derived from UTC timestamps. Cancellation is explicit; archive state belongs to each member.
- **Collaboration:** each membership owns at most one contribution; all payloads remain private until a common reveal time; the creator cannot read other sealed submissions.
- **MVP:** personal and collective capsules, invitations, private contributions and attachments, collective reveal, predictions/reflections, timeline, and core notifications.
- **Implemented baseline:** project configuration, models and migrations, server-rendered routes/templates, a custom design system, invitations, protected contributions/files, reveal, predictions/reflections, and timeline. See the root [README](../README.md) for setup and current limits.

## Consistency and review notes

The requirements use `FR-*`, `NFR-*`, use-case `UC-*`, and test-case `TC-*` identifiers. The route, diagram, database, and roadmap documents use the same concepts and phase names. All diagrams are editable Mermaid source. The implementation follows the approved assumptions for email login, verification, private reflections, and post-deadline withdrawal. Account deletion and retention policy remain production decisions.
