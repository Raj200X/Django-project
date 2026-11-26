# UI/UX Design Specification

## 1. Product personality and interaction principles

TimeCapsule should feel like opening a carefully preserved letter: nostalgic, intimate, calm, and slightly futuristic. The interface uses midnight navy, warm paper-like text, and restrained amber accents. Atmosphere comes from typography, layered light, and a few subtle star/film-grain details—not from clutter, neon, or constant motion.

Principles:

1. **Meaning before metrics:** dates, people, and the capsule story lead; counts and charts are secondary.
2. **Privacy is visible:** before reveal, show each member their own contribution and make the locked boundary explicit. Never show another member's names beside hidden content unless the product decision explicitly permits a roster.
3. **A countdown informs, it does not decide:** show the server-provided target date and timezone; server policy controls access.
4. **Reveal is deliberate but brief:** a 1–2 second lightweight opening transition with a skip control; the content is immediately available to screen readers and reduced-motion users.
5. **Plain language:** “Opens on…” and “Your contribution is sealed” are clearer than internal lifecycle jargon.
6. **No shame in reflection:** outcomes include “not yet,” “changed,” and “unknown,” not only success/failure.

## 2. Information architecture and navigation

**Guest navigation:** Brand → How it works → Sign in / Create account. Invitation links land on a minimal invitation preview and authentication flow.

**Authenticated primary navigation:** Home, My Capsules, Timeline, Notifications, Profile. On desktop, a slim left rail or top navigation; on mobile, a bottom navigation for the four most-used destinations plus a menu. “Create a capsule” is a clear primary action, not a persistent oversized widget.

**Capsule navigation:** Overview, My Contribution (before reveal), Reveal (at/after unlock), Predictions, Reflections. Members never receive a link to another member's sealed contribution. Creator-only controls—edit allowed metadata, invitations, cancel—sit in a clearly labeled management area.

## 3. Design tokens

### Color palette

| Token | HEX | Use |
|---|---|---|
| `--ink-950` | `#080D18` | Page background / night sky. |
| `--ink-900` | `#0D1422` | Primary shell background. |
| `--ink-800` | `#151F31` | Main card surface. |
| `--ink-700` | `#202C40` | Raised surface, hover. |
| `--line-soft` | `#344158` | Borders and dividers. |
| `--paper` | `#F4F0E7` | Primary text. |
| `--text-secondary` | `#C3C6CE` | Secondary copy. |
| `--text-muted` | `#929BAD` | Helper text and inactive labels. |
| `--gold-500` | `#D8B36A` | Primary accent and focus halo. |
| `--gold-300` | `#F0D59B` | Accent highlight / date. |
| `--amber-700` | `#8C5B2F` | Warm supporting accent. |
| `--success` | `#77B89A` | Positive/available status. |
| `--warning` | `#E2B66A` | Deadline approaching. |
| `--danger` | `#E1847C` | Error/cancel action. |

Use text contrast at WCAG AA for body and controls. Amber is not the sole carrier of status; pair it with label/icon. Gradients use `--ink-900` to `--ink-800` with low-opacity gold light. Avoid gold body copy on a light surface.

### Typography

- **Display:** a locally available elegant serif such as Georgia/`Iowan Old Style`, with `serif` fallback; use for hero title, capsule title, and reveal date.
- **Interface/body:** system sans stack (`Inter`, `-apple-system`, `BlinkMacSystemFont`, `Segoe UI`, sans-serif); no remote font dependency required.
- **Scale:** 12/16/20/24/32/48/64 px. Body 16 px with 1.55 line-height; metadata not below 13 px; hero title 48–72 px desktop and 36–44 px mobile.
- Use tabular numerals for countdown digits and dates. Keep line lengths near 60–75 characters.

### Spacing, radii, shadows

- 4 px base scale: `4, 8, 12, 16, 24, 32, 48, 64, 88`.
- Radius: 8 px controls, 14 px compact cards, 22 px feature panels, full pill for chips.
- Borders: 1 px muted line, with brighter gold focus outline. Shadows are soft and low-opacity; avoid floating every card.
- Surface depth uses at most three levels: page, card, modal.

### Component styles

- **Primary button:** gold fill, dark label, 44 px minimum height, 10 px radius. Hover brightens; active shifts down 1 px. Disabled state has clear text and no hover.
- **Secondary button:** transparent/ink surface with 1 px line and paper text; hover surface lightens.
- **Danger:** restrained red outline for destructive actions; confirmation modal for cancellation.
- **Forms:** persistent labels above fields, 48 px minimum input, visible hint/error text, inline validation after submit. Focus ring 2 px gold plus offset. Never use placeholder as only label.
- **Cards:** consistent padding (20/24 px), clear title/action order, not more than one dominant action per card. Capsule cards emphasize date and state.
- **Modal:** opaque ink surface, readable heading, explicit close, focus trap, Escape dismissal when safe, and descriptive confirmation for cancel/revoke.
- **Status:** icon + text + color (Draft, Accepting, Sealed, Revealed, Cancelled); do not use color alone.

### Responsive breakpoints

| Breakpoint | Behavior |
|---|---|
| `<= 480px` | One column; full-width form controls; bottom navigation; stack dates; no side-by-side countdown units if cramped. |
| `481–767px` | One/two-column cards based on width; compact top nav; modal becomes near-full-height sheet. |
| `768–1023px` | Tablet shell; two-column grids; content max width 720 px. |
| `>= 1024px` | Full navigation rail/top nav; main content max width 1200 px; two/three-column card grids. |

Use fluid `clamp()` sizing where practical. Core forms and reveal flow must work at 360 CSS px with browser zoom up to 200% and without horizontal scrolling.

## 4. Screen specifications

The states below are product behavior requirements. Loading can be a short skeleton/placeholder; templates should still provide a meaningful message if JavaScript is unavailable.

| Screen | Purpose, layout and components | Primary / secondary actions | Empty, loading and error states | Responsive behavior |
|---|---|---|---|---|
| **1. Landing Page** | Atmospheric hero with tagline, capsule illustration made from CSS, concise “how it works” three-step band, privacy explanation, sample reveal date, footer. | Primary: Create account. Secondary: Sign in, learn how it works. | No data required. Loading: static-first page. Error: accessible fallback if decorative assets fail. | Hero stacks, display title scales down, illustration moves below copy; reduced motion disables particles. |
| **2. Registration** | Focused centered panel; name, email, password, confirmation, terms/privacy links; progress-free form. | Create account; secondary sign in. | Empty form has instructions. Loading submit state prevents duplicate posts. Errors map to fields; generic existing-account wording avoids enumeration. | Full-width inputs on mobile; no side-by-side fields below 480 px. |
| **3. Login** | Compact panel with email/password, remember-session option if approved, reset link, verification notice. | Sign in; secondary forgot password/register. | Clear generic invalid credentials; loading button; verification resend state. | Same auth shell as registration; large touch controls. |
| **4. User Dashboard** | Greeting, next reveal feature panel, “Your capsules” preview, recent timeline entries, invitation/notification summary, create CTA. | Open next capsule; create capsule. Secondary: view all, timeline, notifications. | New-user empty state proposes personal/group starter path; skeleton panels; errors on each panel with retry. | Mobile prioritizes next reveal, then capsule list; cards become single column. |
| **5. My Capsules** | Filterable list grouped by Upcoming, Accepting, Revealed, Archived; capsule cards show title, role, phase label, date. | Open capsule; create new. Secondary: filter/search, archive revealed item. | Friendly no-capsule guidance; loading skeleton cards; filters yield “No capsules match.” | Desktop grid/list toggle; mobile single-column cards and filter sheet. |
| **6. Create Capsule** | Short staged form: type and identity → dates/timezone → review; explicit deadline/unlock timeline preview. | Save draft or publish. Secondary: cancel/return. | No special empty state; loading save/publish; field errors and date-order conflict explained. | One-column form; date preview below inputs; use native date/time controls with clear timezone. |
| **7. Capsule Details** | Header with cover/title/phase, date rail, capsule description, member-safe overview, creator management panel; own contribution status. | Edit own contribution while accepting; reveal when available. Creator secondary actions: edit metadata/invite/cancel. | Empty description/cover placeholders; loading header; errors redact inaccessible content. | Management moves to collapsible section; date rail vertical. |
| **8. Capsule Invitation Page** | Invitation identity, inviter display name if safe, capsule title and reveal date, sign-in/accept or decline controls. No contribution data. | Accept invitation; secondary decline/sign in. | Invalid/expired/revoked message with request-new-invite guidance; loading token check; no detailed token diagnostics. | Centered narrow layout; actions stack. |
| **9. Participant Contribution** | Private workbench with letter editor, optional group message, prediction rows, private attachment uploader, saved status and deadline reminder. | Save/update own contribution; add prediction/file. Secondary: preview own entry, remove own file before deadline. | First-entry prompts; upload progress; validation and storage errors per item. Never show peers' content. | Mobile section accordions; sticky save action; upload controls full width. |
| **10. Locked Capsule** | Quiet cover panel, title, creation date, target reveal instant, explanation that entries are sealed; own contribution link if member. | View/edit own contribution before deadline; return to dashboard. | No empty capsule state; loading uses capsule shell; no access errors leak membership. | Compact vertical panel; date remains prominent and wraps safely. |
| **11. Capsule Countdown** | Large tabular days/hours/minutes, clear target date in selected timezone, short contextual message, static progress ring/bar optional. | Return to capsule; edit own entry if accepting. | Countdown script failure falls back to absolute date; loading uses server date; after boundary page redirects/refreshes into reveal only after server check. | Digits wrap to two rows; avoid tiny labels. `prefers-reduced-motion` disables transitions. |
| **12. Capsule Reveal Experience** | Cover/title/date, short opening transition, then ordered participant-memory chapters; each contribution displays author, submitted context, text, attachments, and predictions only if authorized. | Begin/skip reveal; continue into memories/reflections. Secondary: download permitted attachment, jump to a participant chapter. | Empty eligible set gets a warm “The capsule is open; no entries were submitted” message; loading skeleton; attachment failures isolated. | Chapters become single column; desktop may use restrained timeline rail. Keyboard skip and screen-reader announcement included. |
| **13. Unlocked Capsule Details** | Persistent details view after reveal with collective memory list, prediction entry points, dates, member-safe metadata. | Add reflection; review predictions; download allowed files. Secondary: archive for me, return to timeline. | No submitted contributions state; loading list; per-file errors don't block remaining content. | Single-column reading width; attachments wrap; sticky chapter nav collapses on mobile. |
| **14. Prediction Management** | List/table of original prediction, category, expected date, outcome/reflection status; original wording visually preserved. | Add reflection/update outcome after reveal. Secondary: filter by category/status. | Before reveal, show only user's own predictions with sealed marker; no predictions state invites adding one. Loading list; errors scoped to reflection form. | Desktop table becomes stacked prediction cards; controls remain visible. |
| **15. Reflection Page** | Focused writing surface, linked original prediction, outcome choices (achieved/partly/not yet/changed/unknown), optional note prompts. | Save reflection. Secondary: return to capsule/predictions. | Prompt-based empty editor; loading save; errors explain linked prediction mismatch or unavailable reveal. | One-column text editor; sticky save on small viewport; no auto-save claim unless implemented. |
| **16. Memory Timeline** | Vertical chronological rail with capsule creation, deadline, reveal, own contribution, and reflection events; filter by year/type. | Open event/capsule. Secondary: filter and jump to date. | New-user empty state links to create capsule; loading skeleton; missing capsule event shown gracefully. | Rail moves to left edge on mobile; timeline cards use full width and date labels remain readable. |
| **17. Notification Center** | Unread/read grouping, concise event title and timestamp, linked capsule target, mark-read controls. | Open notification destination; mark read. Secondary: mark all read, preferences. | “You’re all caught up”; loading rows; retry for fetch failure. | Simple stacked rows; metadata below title. |
| **18. Profile and Settings** | Identity/profile form, timezone selector, verification status, email preferences, password/security links, account support/delete policy. | Save profile/preferences. Secondary: change password, sign out. | Unverified state shows resend; loading settings; field-level validation and save confirmation. | Single-column sections; timezone selector searchable on mobile. |
| **19. Administrative Dashboard** | Staff-only operational counts and queues: users, pending invite delivery errors, storage/health metadata, recent content-free activity. | Manage account status; review operational event metadata. Secondary: retry a delivery where safe. | Empty queues show no action needed; loading metrics; service errors indicate unavailable dependency. | Table rows become cards; privileged actions require confirmation. No contribution body, prediction text, reflection body, raw token, or file URL appears. |

## 5. Low-fidelity wireframes

### Dashboard (desktop)

```text
+ Brand / Home / Capsules / Timeline / Notifications / Profile ----------------+
| Good evening, Sam                         [+ Create a capsule]                 |
| +------------------ Next reveal -------------------------------------------+  |
| | Class of 2026                 Opens 01 Jun 2027, 10:00 IST                 |  |
| | sealed for 193 days                              [Open countdown]          |  |
| +-------------------------------------------------------------------------+  |
| Your capsules                                      Recent memories           |
| [Accepting card] [Sealed card] [Revealed card]     [timeline event]          |
+-------------------------------------------------------------------------------+
```

### Reveal (mobile)

```text
+------------------------------+
| < Capsules                    |
| CLASS OF 2026                 |
| Opened 1 June 2027            |
| [Skip opening animation]      |
|------------------------------|
| A message from Sam            |
| “Dear future me…”             |
| [photo attachment]            |
| Predictions                   |
| [Compare outcome]             |
|------------------------------|
| A message from Asha            |
| ...                            |
+------------------------------+
```

### Contribution workbench

```text
Capsule identity / reveal date
Your letter                    [private until reveal]
[large labeled text area]
Group message                  [also sealed]
[text area]
Predictions                    [+ Add prediction]
Attachments                    [Choose files]
[Save contribution]     Saved at 14:32
```

## 6. Motion and accessibility

- Only animate opacity/transform and modest light changes. Avoid scroll-jacking, autoplay audio/video, flashing, and long waits.
- Support `prefers-reduced-motion: reduce`; reveal animation has an immediate skip and never blocks keyboard/screen-reader access.
- Use semantic headings/landmarks, label every field, associate errors with `aria-describedby`, announce saved/error/reveal state through a polite live region, and preserve visible focus.
- Minimum 44×44 CSS px touch target where practical; focus indicator must be distinct from hover; controls cannot rely only on color.
- Countdown text updates no more than once per minute for screen readers; provide the absolute reveal date at all times.
- Images have descriptive alt text or empty alt when decorative. The capsule cover must not be the only way to identify the capsule.
- Test 200% zoom, keyboard-only completion of invitation and reveal, contrast, mobile orientation, and reduced motion.
