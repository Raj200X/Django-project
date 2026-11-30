# 🏺 TimeCapsule — Architectural & Technical Documentation Report
**Version:** 2.0.0 • **Project Status:** Production Ready • **Classification:** Full-Stack Web Application

---

## 📑 Table of Contents
1. [Executive Summary & System Vision](#1-executive-summary--system-vision)
2. [High-Level Architecture & Tech Stack](#2-high-level-architecture--tech-stack)
3. [Domain Models & Database Architecture](#3-domain-models--database-architecture)
4. [Temporal Security Engine (RevealEngine)](#4-temporal-security-engine-revealengine)
5. [Private Media & File Ingestion Pipeline](#5-private-media--file-ingestion-pipeline)
6. [RESTful API Specification](#6-restful-api-specification)
7. [Frontend Architecture & Dark Luxe Bento Grid UI](#7-frontend-architecture--dark-luxe-bento-grid-ui)
8. [Security, Access Control & Integrity Checks](#8-security-access-control--integrity-checks)
9. [Deployment & Operations Playbook](#9-deployment--operations-playbook)
10. [Repository File Map](#10-repository-file-map)

---

## 1. Executive Summary & System Vision

> [!NOTE]
> **TimeCapsule** is an archival web platform designed to preserve digital memories, reflective essays, multimedia artifacts, and future predictions inside cryptographically secured digital vaults that remain sealed until an exact target timestamp.

Unlike traditional cloud storage drives where contents remain continuously readable, **TimeCapsule** strictly enforces a **unidirectional temporal lock**:
- Before the unlock date, entries are inaccessible to anyone (including collaborators and system administrators).
- Content cannot be leaked via API tampering, local clock alteration, or direct media URL guessing.
- Once the reveal timestamp passes, the vault transitions to an open state, unlocking all letters, predictions, and media alongside interactive celebration events.

---

## 2. High-Level Architecture & Tech Stack

```mermaid
flowchart TD
    subgraph ClientLayer ["Client Layer (Browser)"]
        UI["React 19 Frontend<br/>(Vite + Tailwind CSS v4 + Framer Motion)"]
    end

    subgraph GatewayLayer ["Reverse Proxy & Static Layer"]
        Nginx["Nginx / Cloudflare CDN"]
        ViteBuild["Static Assets & React Bundle<br/>(/frontend/dist/)"]
    end

    subgraph AppLayer ["Application Layer (Python / Django)"]
        WSGI["Gunicorn WSGI / ASGI Server"]
        DjangoCore["Django 5.2+ Core Engine"]
        API["REST API Router (/api/)"]
        RevealEngine["RevealEngine (Temporal Policy Engine)"]
        StorageEngine["Private Media FileSystemStorage"]
    end

    subgraph DataLayer ["Data & Storage Layer"]
        Postgres[("PostgreSQL Database<br/>(psycopg 3)")]
        DiskStorage[("Isolated Private Vault<br/>(/private_media/attachments/)")]
    end

    UI -->|"HTTPS (REST + Cookies)"| Nginx
    Nginx -->|"Static / CSS / JS"| ViteBuild
    Nginx -->|"API Proxy (/api/)"| WSGI
    WSGI --> DjangoCore
    DjangoCore --> API
    API --> RevealEngine
    API --> StorageEngine
    RevealEngine --> Postgres
    StorageEngine --> DiskStorage
    StorageEngine -.->|"Metadata & SHA-256"| Postgres
```

### 🛠️ Technology Stack Matrix

| Layer | Technology | Version / Spec | Key Role |
| :--- | :--- | :--- | :--- |
| **Frontend Framework** | React | `19.0.0` | Declarative UI, state management, client routing |
| **Build Tooling** | Vite | `v6.4.6` | Sub-second HMR and production asset bundling |
| **Styling & Design** | Tailwind CSS | `v4.0.0` | Dark Luxe theme, archival colors, Bento grid layouts |
| **Animations** | Framer Motion & Confetti | `^12.4.7` | Vault unlocking transitions, micro-interactions |
| **Icons** | Lucide React | `^1.16.0` | Minimal archival icons (Locks, Quills, Clocks, Eyes) |
| **Backend Framework** | Django | `5.2+` | ORM, session authentication, CSRF, security middleware |
| **Language Runtime** | Python | `3.13` | Backend execution engine |
| **Database Adapter** | Psycopg 3 | `^3.2` | High-performance PostgreSQL driver |
| **Database Engines** | PostgreSQL / SQLite | Postgres 16 / SQLite 3 | Dual-engine support (Prod vs Local Dev) |
| **File Storage** | Django `FileSystemStorage` | Encrypted / Private | Isolated private media storage with magic byte inspection |

---

## 3. Domain Models & Database Architecture

```mermaid
erDiagram
    User ||--o{ CapsuleMembership : "holds"
    User ||--o{ Notification : "receives"
    User ||--o{ ActivityLog : "triggers"
    User ||--o{ CapsuleInvitation : "invites / invited"
    
    Capsule ||--o{ CapsuleMembership : "contains"
    Capsule ||--o{ CapsuleInvitation : "has"
    Capsule ||--o{ ActivityLog : "logs"
    
    CapsuleMembership ||--o| CapsuleContribution : "submits"
    CapsuleMembership ||--o{ Reflection : "writes"
    
    CapsuleContribution ||--o{ CapsuleAttachment : "stores"
    CapsuleContribution ||--o{ Prediction : "records"
    Prediction ||--o{ Reflection : "reflects on"
```

### Core Entities & Schemas

#### 1. `User` ([`apps/accounts/models.py`](file:///Users/raj/Desktop/django-project/apps/accounts/models.py))
- Custom `AbstractBaseUser` replacing legacy usernames with verified email addresses.
- **Fields:** `id` (UUID), `email` (unique, lowercase), `display_name`, `email_verified`, `timezone`, `email_notifications`, `is_staff`, `created_at`.

#### 2. `Capsule` ([`apps/capsules/models.py`](file:///Users/raj/Desktop/django-project/apps/capsules/models.py))
- The root archival container representing personal or collaborative vaults.
- **Fields:**
  - `id`: UUID primary key.
  - `title`: Capsule title (`max_length=140`).
  - `kind`: `personal` vs `collective`.
  - `privacy`: `private`, `unlisted`, or `public`.
  - `contribution_deadline`: Cutoff timestamp for accepting letters/files.
  - `unlock_at`: The exact temporal reveal timestamp.
  - `published_at` & `cancelled_at`: Lifecycle boundary timestamps.
- **Constraints:** `CheckConstraint(unlock_after_deadline)` enforces `unlock_at >= contribution_deadline`.

#### 3. `CapsuleContribution` & `CapsuleAttachment` ([`apps/memories/models.py`](file:///Users/raj/Desktop/django-project/apps/memories/models.py))
- **`CapsuleContribution`:**
  - `membership`: One-to-one foreign key with `CapsuleMembership`.
  - `letter_text` & `group_message`: Private personal letters vs shared group messages.
  - `state`: Enforced transition between `draft` and `submitted`.
- **`CapsuleAttachment`:**
  - `storage_key`: Unique string path on disk (`attachments/<uuid4>.ext`).
  - `original_name`: Sanitized user filename.
  - `detected_mime_type`: Sniffed MIME type from magic byte inspection.
  - `byte_size`: File size in bytes (`CheckConstraint(byte_size > 0)`).
  - `sha256`: Cryptographic digest of file contents.
  - `scan_state`: Validation state (`clean` vs `rejected`).

#### 4. `Prediction` & `Reflection` ([`apps/memories/models.py`](file:///Users/raj/Desktop/django-project/apps/memories/models.py))
- Allows users to record bets/forecasts for the future before sealing.
- After unlocking, members record `Reflection` entries with an `outcome` rating (`true`, `false`, `partially`, `indeterminate`).

---

## 4. Temporal Security Engine (`RevealEngine`)

```mermaid
stateDiagram-v2
    [*] --> Draft : Capsule Created
    Draft --> Accepting : Creator Publishes Capsule
    Accepting --> Sealed : now() >= contribution_deadline
    Sealed --> Revealed : now() >= unlock_at
    Draft --> Cancelled : Creator Cancels
    Accepting --> Cancelled : Creator Cancels
    Revealed --> [*] : Permanently Preserved
```

The temporal guarantee is encapsulated in [`apps/capsules/policies.py`](file:///Users/raj/Desktop/django-project/apps/capsules/policies.py).

### Temporal Phase Rules
```python
@staticmethod
def phase(capsule, now=None):
    now = now or RevealEngine.now()
    if capsule.cancelled_at is not None:
        return CapsulePhase.CANCELLED
    if capsule.published_at is None:
        return CapsulePhase.DRAFT
    if now < capsule.contribution_deadline:
        return CapsulePhase.ACCEPTING
    if now < capsule.unlock_at:
        return CapsulePhase.SEALED
    return CapsulePhase.REVEALED
```

### Access Decision Matrix

| Resource | `DRAFT` Phase | `ACCEPTING` Phase | `SEALED` Phase | `REVEALED` Phase |
| :--- | :--- | :--- | :--- | :--- |
| **Capsule Metadata** | Creator only | Active Members | Active Members | Active Members & Public (if configured) |
| **Own Contribution** | Editable by Author | Editable by Author | Read-Only to Author | Viewable |
| **Other Members' Letters** | ⛔ **Blocked** | ⛔ **Blocked** | ⛔ **Blocked** | ✅ **Decrypted / Viewable** |
| **Attachment Downloads** | Author only | Author only | ⛔ **Blocked to all** | ✅ **Authorized Members** |
| **Write Reflections** | ⛔ **Blocked** | ⛔ **Blocked** | ⛔ **Blocked** | ✅ **Enabled** |

---

## 5. Private Media & File Ingestion Pipeline

To prevent unauthorized direct access via URL scraping or CDN leaks, files bypass standard public web roots.

```mermaid
sequenceDiagram
    autonumber
    actor User as User / Client
    participant API as Django API Controller
    participant Val as Storage Validator
    participant Disk as Private Disk Vault
    participant DB as PostgreSQL Database

    User->>API: POST /api/capsules/<id>/contribute/ (Multipart File)
    API->>Val: validate_upload(file)
    Val->>Val: Check size (1B - 10MB)
    Val->>Val: Inspect first 32 bytes (Magic Bytes)
    Val->>Val: Compute SHA-256 Digest
    Val-->>API: Validated (safe_name, ext, mime, sha256)
    
    API->>Disk: save_private_upload(file)
    Disk-->>API: storage_key (e.g. attachments/4f6d3b...png)
    
    API->>DB: INSERT into CapsuleAttachment (atomic)
    DB-->>API: Success (ID: uuid4)
    API-->>User: 200 OK (Contribution Saved)

    Note over User,DB: --- When Capsule is SEALED (Attempted Download) ---
    User->>API: GET /api/attachments/<id>/download/
    API->>API: RevealEngine.can_access_attachment()
    API-->>User: 403 Forbidden (Sealed Vault)

    Note over User,DB: --- After Reveal Date (now >= unlock_at) ---
    User->>API: GET /api/attachments/<id>/download/
    API->>API: RevealEngine.can_access_attachment() -> ALLOWED
    API->>Disk: Stream binary file
    Disk-->>API: Raw Bytes
    API-->>User: 200 OK (FileResponse with Content-Type)
```

---

## 6. RESTful API Specification

Base URL: `/api/` • Authentication: Session Cookie (`sessionid`) + CSRF Token

### 🔑 Authentication Endpoints
- `POST /api/auth/register/` — Create new account (`email`, `password`, `display_name`).
- `POST /api/auth/login/` — Authenticate and issue secure session cookie.
- `POST /api/auth/logout/` — Invalidate session.
- `GET  /api/auth/me/` — Retrieve authenticated user profile and unread notification counter.
- `POST /api/auth/profile/` — Update timezone and notification preferences.

### 📦 Capsule Management Endpoints
- `GET  /api/capsules/` — List all capsules the user is participating in or owns.
- `POST /api/capsules/create/` — Create a new capsule vault.
- `GET  /api/capsules/<uuid:id>/` — Retrieve full capsule details, countdown status, and member roster.
- `PATCH /api/capsules/<uuid:id>/update/` — Update title, description, or deadlines (Draft phase only).
- `POST /api/capsules/<uuid:id>/publish/` — Transition from Draft to Accepting.
- `GET  /api/capsules/<uuid:id>/reveal/` — Fetch decrypted letters, predictions, and attachments (Revealed phase only).

### 💌 Memories & Attachment Endpoints
- `POST /api/capsules/<uuid:id>/contribute/` — Submit or update draft memory entry with attachments.
- `GET  /api/attachments/<uuid:id>/download/` — Secure streamed file download.
- `POST /api/capsules/<uuid:id>/predictions/` — Add a future prediction statement.
- `POST /api/capsules/<uuid:id>/reflections/` — Submit an outcome reflection post-reveal.

### 🤝 Invitations Endpoints
- `POST /api/capsules/<uuid:id>/invite/` — Send email invitation.
- `GET  /api/invitations/<token>/preview/` — Cryptographic invite preview without signing in.
- `POST /api/invitations/<token>/accept/` — Accept invitation and join capsule roster.

---

## 7. Frontend Architecture & Dark Luxe Bento Grid UI

The frontend is housed in [`frontend/`](file:///Users/raj/Desktop/django-project/frontend/) and follows an Archival Dark Luxe aesthetic (`#0c0d12` obsidian background with `#c89a4b` aged gold accents).

### Component Hierarchy
```
App.jsx (Root Routing & Toast Provider)
  ├── Navbar.jsx (Logo, Vault Status, Unread Notification Bell, User Avatar)
  ├── AuthModal.jsx (Sign In / Registration Modal)
  ├── CreateCapsuleModal.jsx (Archival Vault Configuration Wizard)
  └── Views:
       ├── DashboardView.jsx (Bento Grid of active, sealed, and unlocked archives)
       │    └── BentoCapsuleCard.jsx (Dynamic multi-span card with countdown)
       │         └── CountdownClock.jsx (Tick-by-tick temporal flip clock)
       ├── CapsuleDetailView.jsx (Roster, contribution status, vault lock action)
       ├── TimelineView.jsx (Chronological order of future unlocks)
       ├── PredictionsView.jsx (Global tracker of unresolved future predictions)
       └── ProfileView.jsx (Timezone, verification status, preferences)
```

### Bento Grid Layout System
The dashboard employs an adaptive Bento Grid where card sizes correspond to urgency:
- **Featured Vault (Hero Span)**: Capsules closest to unlocking span 2 columns and 2 rows with real-time countdown clocks.
- **Sealed Vaults**: Compact bordered cards featuring padlock icons, wax seal animations, and time-remaining indicators.
- **Revealed Vaults**: Decorated with open-vault banners and immediate access triggers to memories.

---

## 8. Security, Access Control & Integrity Checks

> [!IMPORTANT]
> The security architecture ensures zero-trust protection across all access layers:

1. **CSRF & Session Hardening**:
   - `SESSION_COOKIE_HTTPONLY = True` (Prevents XSS cookie theft).
   - `SESSION_COOKIE_SAMESITE = 'Lax'` (CSRF defense).
   - `SECURE_CONTENT_TYPE_NOSNIFF = True` & `X_FRAME_OPTIONS = 'DENY'`.
2. **Timing-Safe Token Digests**:
   - Invitation tokens are never stored in plaintext in the database.
   - Tokens are hashed using SHA-256 (`token_digest`) before lookup.
3. **MIME Type Spoofing Defense**:
   - Attackers renaming `script.php` or `malware.exe` to `image.jpg` are rejected via binary header inspection (`lambda b: b.startswith(b"\xff\xd8\xff")`).
4. **Database Check Constraints**:
   - Submissions strictly enforced: `Q(state="submitted", submitted_at__isnull=False) | Q(state="draft", submitted_at__isnull=True)`.
   - Positive file sizes: `CheckConstraint(byte_size > 0)`.
   - Temporal sequence: `unlock_at >= contribution_deadline`.

---

## 9. Deployment & Operations Playbook

### Production Architecture
- **Web Server:** Nginx (acting as Reverse Proxy, TLS terminator, and static asset server).
- **Application Server:** Gunicorn with 3-4 worker processes.
- **Database:** Managed PostgreSQL instance (AWS RDS, Neon, or Supabase).
- **Static Assets:** Built React files (`npm run build`) collected into `STATIC_ROOT` via `python manage.py collectstatic`.

### Environment Configuration Checklist

| Variable | Development Value | Production Requirement |
| :--- | :--- | :--- |
| `DEBUG` | `True` | **`False`** (Mandatory) |
| `SECRET_KEY` | `development-only-...` | High-entropy random 50+ character string |
| `ALLOWED_HOSTS` | `127.0.0.1,localhost` | Your domain (e.g. `timecapsule.app`) |
| `POSTGRES_DB` | *(None / SQLite)* | PostgreSQL database name |
| `POSTGRES_HOST` | *(None / SQLite)* | PostgreSQL host address |
| `POSTGRES_USER` | *(None / SQLite)* | PostgreSQL username |
| `POSTGRES_PASSWORD` | *(None / SQLite)* | Secure PostgreSQL password |
| `EMAIL_BACKEND` | `console.EmailBackend` | `smtp.EmailBackend` (SendGrid / AWS SES) |

---

## 10. Repository File Map

```
/Users/raj/Desktop/django-project
├── manage.py                          # Django CLI management script
├── requirements.txt                   # Production Python dependencies
├── config/                            # Project configuration root
│   ├── settings.py                    # 12-factor configuration & security rules
│   ├── urls.py                        # Top-level routing (API, Static, Core)
│   └── wsgi.py                        # WSGI entrypoint for Gunicorn
├── apps/                              # Modular Django applications
│   ├── accounts/                      # Auth, User model, signals, forms
│   ├── capsules/                      # Vault models, lifecycle services, RevealEngine
│   ├── memories/                      # Contributions, Attachments, Predictions, Storage
│   ├── invitations/                   # Cryptographic invite tokens & acceptance flow
│   ├── notifications/                 # In-app notification dispatcher
│   ├── core/                          # Activity log, timezone middleware, base views
│   └── api/                           # Unified JSON REST API endpoints
├── frontend/                          # React 19 Single Page Application
│   ├── src/
│   │   ├── api.js                     # Centralized API fetch client with session auth
│   │   ├── App.jsx                    # Core application layout and view router
│   │   ├── components/                # Bento cards, countdown clocks, confetti
│   │   └── views/                     # Dashboard, Detail, Timeline, Auth views
│   ├── package.json                   # Node.js dependencies
│   └── vite.config.js                 # Vite build & proxy configuration
└── design-system/
    └── MASTER.md                      # Dark Luxe Archival UI Design Guidelines
```

---
*Report generated for TimeCapsule project review and technical documentation.*
