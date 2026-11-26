# Design System Master Specification: TimeCapsule Pro Max

**Project:** TimeCapsule  
**Framework:** React 19 + Tailwind CSS + Framer Motion + Lucide  
**Design Archetype:** Dark Luxe Bento Grid & Tactical Archival  
**Target:** Ultra-polished, high-density, accessible, production-grade interface.

---

## 1. Color Palette & Semantic Tokens

### Canvas & Surfaces
- `bg-canvas`: `#08090d` (Deep Obsidian Base)
- `bg-surface-1`: `#0f121d` (Base Bento Card Background)
- `bg-surface-2`: `#151928` (Elevated Panel / Inset Field)
- `bg-surface-hover`: `#1c2136` (Interactive Hover Surface)
- `border-subtle`: `rgba(255, 255, 255, 0.07)` (Hairline divider)
- `border-prominent`: `rgba(255, 255, 255, 0.14)` (Active card border)
- `border-accent`: `rgba(245, 158, 11, 0.35)` (Burnished Gold Highlight)

### Accents & Signatures
- **Luxe Amber (Primary)**: `#f59e0b` (Light: `#fbbf24`, Deep: `#d97706`)
- **Celeste Cyan (Secondary / Open)**: `#38bdf8` (Light: `#7dd3fc`, Deep: `#0284c7`)
- **Emerald Mint (Revealed / Unlocked)**: `#10b981` (Light: `#34d399`, Deep: `#059669`)
- **Rose Coral (Urgent / Expired / Error)**: `#f43f5e` (Light: `#fb7185`, Deep: `#e11d48`)
- **Indigo Violet (Collective / Group)**: `#818cf8` (Light: `#a5b4fc`, Deep: `#6366f1`)

### Typography
- **Heading Display**: `'Playfair Display', Georgia, serif`
- **Interface Body**: `'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif`
- **Metrics & Technical Data**: `'JetBrains Mono', ui-monospace, monospace` (with `tabular-nums`)

---

## 2. Layout Structure: Bento Grid Architecture

The dashboard and capsule views adhere to an asymmetrical Bento Grid:
- **Card A (Span 2x2 or 2x1)**: Hero Next Reveal Watcher (Live circular countdown dial + timeline progression).
- **Card B (Span 1x1)**: Primary Metric (Sealed Archives & Pending Submissions).
- **Card C (Span 1x1)**: Quick Forge Action (Interactive gradient trigger).
- **Card D (Span 1x1)**: Recent Activity & Milestones.
- **Card Grid (Span 1-3)**: Capsule Catalog with progress gauges, participant avatar clusters, and status stamps.

---

## 3. Component Design & Micro-Interactions

### A. Capsule Card
- Crisp 1px hairline border with directional sheen on hover.
- Time progress bar indicating elapsed time between creation, deadline, and unlock date.
- Participant avatar overlapping stack with count indicator (`+3`).
- Clean status badge:
  - `[ACCEPTING ENTRIES]` (Cyan)
  - `[SEALED VAULT]` (Amber)
  - `[UNLOCKED]` (Emerald)
  - `[DRAFT]` (Slate)

### B. Countdown Dial Component
- Large, bold tabular monospace numerals with unit labels (`DAYS`, `HRS`, `MIN`, `SEC`).
- Radial SVG progress track or linear segmented gauge showing percent to unlock.

### C. Contribution Studio
- Split or tabbed layout: Letter Parchment vs. Structured Forecasts.
- Attachment Cards: File icon, detected mime badge, byte weight, download trigger, delete action.
- Prediction Cards: Statement with category chip, target date tag, and reflection status.
- Seal Action: Prominent wax-seal style CTA with verification warning.

### D. Unlocked Vault Experience
- Unlocked banner with celebration trigger.
- Individual member letter showcases with authentic stationery styling.
- Interactive media carousel / download gallery.
- Retrospective commentary module.

---

## 4. Anti-Patterns to Avoid
1. No fuzzy, low-contrast neon drop shadows or blurry background blobs.
2. No generic icon-only buttons without accessible labels or tooltips.
3. No fake countdowns; all time gates are server-authoritative.
4. No clashing, uncoordinated rainbow badge ramps.
5. No cluttered, illegible micro-text.
