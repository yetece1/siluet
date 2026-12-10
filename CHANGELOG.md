# Changelog

## 2.1.0 — 2026-12

### Interface
- New emblem: the left half of a fingerprint whose ridges run on to the right as table rows. It is the app, window and package icon (PNG, ICO), sits next to the wordmark in the sidebar and in the password dialogs, and draws itself once on the start screen.
- Depth on the ink-and-paper look: soft shadows under the sidebar, cards, the drop zone and the primary buttons; gentle top-down gradients and a lighter top edge on surfaces; a halo on the active step.
- Motion: pages slide and fade between Files → Review → Output and between the start and project views, review checks appear one after another, the progress ring eases to each new value, cards and primary buttons lift on hover and sink when pressed, and a successful run ends with the emblem's rows extending and a check.
- All motion stays under 400 ms and never blocks input. It is off when `SILUET_NO_ANIMATION=1` is set, on headless Qt platforms (tests, screenshot tool) and when Windows or macOS has UI effects turned off.
- Bolder surfaces: the window background is a paper/ink wash with a faint cinnabar glow and a light grain instead of a flat fill; cards, sidebar, buttons and role pickers carry visible gradients and a light top edge; the start screen leads with a 140 px emblem on a cinnabar glow and a two-line headline with the key word in accent.
- Files step: accent drop zone (dashed accent border, accent upload tile, glow while dragging), accent-banded group rows, rounded row hover, rounded role pickers with a chevron, and newly added rows fade in from top to bottom. Password dialogs sit on a shadowed card.
- Completed steps show an accent ring and a gradient connector.
- `tools/make_icons.py` regenerates the icons from `packaging/emblem-dark.svg`.

## 2.0.0 — 2026-11

First public release under the name **Silüet** (previously an internal tool called "HTS Anonimleştirici").

### Security
- Phone numbers and national IDs are now fully regenerated. The previous version changed only the last four digits, which left about 10,000 candidates per phone number.
- Generated national IDs always have an invalid checksum.
- The same subscriber written as `0532…`, `90532…`, `+90 532…` or `532…` maps to the same pseudonym.
- The project file is encrypted with a user password (scrypt + AES-256-GCM). Projects from v1 are migrated on open: a backup is taken, the migration is verified, then the plain-text backup is securely deleted.
- OS-level project lock; bounded KDF parameters; masked crash logs.

### Interface
- New PySide6 interface with a sidebar and three steps: Files → Review → Output.
- Turkish and English, light and dark themes.
- Drag-and-drop, content-based pairing, inline role fixes and moving files between groups.
- Continuous pre-run checks, background processing with safe cancel, inline results.

### Distribution
- Windows and Linux builds from CI with launch smoke tests.
- The Linux package does not bundle host system libraries, so it starts on current distributions such as Arch/CachyOS.
