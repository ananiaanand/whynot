# Design System --- Personal Growth Tracker

## 1. Creative direction

**Working direction:** "The Practice Ledger" --- a personal development
journal that feels like an editorial field notebook crossed with a
pixel-art progress tracker.

The interface should be bold but calm: strong black typography, warm
paper-white surfaces, vivid orange signals, crisp pixel geometry, and
occasional hand-drawn marks. Avoid generic gradients, glassmorphism, and
overly polished corporate dashboard patterns.

## 2. Colour system

  Token          Hex         Usage
  -------------- ----------- ------------------------------------------------
  Ink            `#171717`   Primary text, dark surfaces, outlines
  Paper          `#FFFDF7`   Main background
  Orange         `#F26A21`   Primary action, current day, future/rest cells
  Soft orange    `#F8B27D`   Secondary orange surface
  Mid grey       `#A7A7A2`   Historical completed grid cells
  Light grey     `#E8E6DF`   Dividers, disabled surfaces
  White          `#FFFFFF`   Cards and contrast surfaces
  Success dark   `#315B45`   Saved/complete confirmation, sparingly
  Warning        `#9A4B16`   Validation and reminder states

Use orange intentionally. Do not make every button, icon, and border
orange. Ensure text contrast meets WCAG AA where practical. Grey and
orange states must also have labels/patterns so the grid is
understandable without colour perception.

## 3. Typography

Use an editorial pairing: - **Display/headlines:** a high-character
serif such as Fraunces or DM Serif Display. - **UI/body:** a clean sans
such as Inter or Manrope. - **Numbers/metadata:** a monospaced face such
as IBM Plex Mono.

Suggested hierarchy: - Display title: 32--40 px, bold or expressive
serif. - Screen title: 26--30 px. - Section title: 18--22 px. - Body:
15--17 px. - Metadata/labels: 11--13 px, monospaced or tracked
uppercase. - Large progress number: 36--48 px, monospaced.

Keep long journal text highly readable. Use expressive display type only
for short headings and moments of emphasis.

## 4. Pixel and hand-drawn language

### Pixel-inspired elements

-   Square contribution cells with 2--4 px gaps.
-   Hard-edged 1--2 px borders.
-   Small pixel cursor, star, spark, or check motifs.
-   Tiny pixel-style status marks and milestone stamps.
-   Use pixel motifs as accents, not as the primary body font.

### Hand-drawn elements

-   Occasional imperfect underline beneath a key word.
-   Margin arrows, circles, stars, tiny doodles, and handwritten
    annotations.
-   A small "field note" stamp on reflection cards.
-   Hand-drawn speech bubbles around companion messages.
-   Slightly irregular decorative strokes, while keeping interactive
    controls geometrically consistent.

Do not let decorative marks overlap text or reduce touch target clarity.

## 5. Layout principles

-   Editorial composition: clear hierarchy, generous whitespace,
    asymmetrical accents.
-   Use a 4/8 px spacing scale.
-   Main content width should remain comfortable on tablets; mobile uses
    a single-column layout.
-   Cards can use square or lightly rounded corners (4--10 px); avoid
    excessive pill shapes.
-   Use thin ink outlines and subtle paper-like surfaces.
-   Primary tap targets should be at least 44--48 px.
-   Keep the most important action visible without scrolling on the
    Today screen.

## 6. Core components

### Buttons

-   Primary: orange fill, ink text, strong 1--2 px ink border.
-   Secondary: paper fill, ink border, ink text.
-   Destructive: restrained red/warning treatment with confirmation.
-   Pressed state: slight 1--2 px offset or shadow change; no bouncy
    motion that slows use.

### Skill card

-   Skill name in strong type.
-   Today's logged minutes and star rating.
-   Compact weekly strip or mini bar.
-   Clear state: "Add today's practice" / "Logged today" / "Archived".
-   Avoid showing a disabled-looking card for a skill that can still be
    viewed.

### Time-entry control

-   Large numeric minutes display.
-   Minus and plus stepper, plus optional direct numeric entry.
-   Quick-add chips such as `+5`, `+15`, `+30`.
-   Label the unit as minutes. Do not depend on a literal keyboard space
    bar.

### Star rating

-   Five large tappable stars with accessible labels ("1 of 5", etc.).
-   Selected stars use orange; unselected stars use light grey/outline.
-   Always show a text value alongside the stars for accessibility.

### Reflection editor

-   Paper-like writing surface with a small "TODAY'S FIELD NOTE" label.
-   Comfortable line height and minimal chrome.
-   Save state visible: Saving / Saved / Offline draft / Error.
-   Past entries use read-only typography, not a disabled form
    appearance.

### Calendar

-   Month grid with strong current-day outline.
-   Tiny pixel markers for practice and reflection.
-   Past dates are selectable and read-only; future dates show a lock
    motif.
-   Selected date details appear below the calendar.
-   Use text labels/icons in addition to colour.

### 1,509-cell journey grid

-   Square cells in a horizontally scrollable grid if needed.
-   Grey `#A7A7A2`: imported completed history (1,022 initial cells).
-   Orange `#F26A21`: future/rest days (487 initial cells).
-   Current day: orange outline or a distinct hatch/marker.
-   Once completed under the agreed rule, the current cell moves to the
    completed grey state.
-   Add a legend: "Completed", "Upcoming", "Today".
-   Provide a count and date range above/below the grid.
-   On tap, announce the date and status and open that day's view when
    applicable.
-   Do not imply the imported grey baseline is verified daily activity
    unless records were actually imported.

### Companion character

-   A warm, expressive illustrated girl character with a small pixel-art
    accent (hair clip, star, or notebook).
-   Editorial cut-out / sticker-like treatment with hand-drawn speech
    bubbles.
-   Character should feel supportive and lively, not childish or
    judgmental.
-   Use a few intentional states: idle, greeting, listening, thinking,
    encouraging, dismissed.
-   Motion should be subtle and short; support reduced motion with a
    static illustration.
-   Voice controls must clearly show listening, processing, speaking,
    and microphone-off states.

## 7. Screen direction

### Today / Home

-   Header: date in monospaced uppercase; large editorial greeting.
-   Hero line: "A little progress, recorded."
-   Active skills as stacked cards.
-   A prominent reflection shortcut.
-   Compact weekly progress and journey-grid preview.
-   Avoid cluttering the home screen with all historical statistics.

### Skills

-   Clear "Your skills" heading.
-   Add-skill action as a high-contrast orange button.
-   Skill list with category/description as quieter metadata.
-   Archived skills in a separate collapsed section.

### Skill detail

-   Skill title and optional hand-drawn underline.
-   Weekly totals and average rating.
-   Daily log list with date, minutes, rating, and note.
-   Today's input area at the top; historical records read-only.

### Calendar and reflections

-   Calendar at top, selected-day details beneath.
-   Reflection is visually distinct from practice entries.
-   Past reflection appears as a readable journal page with a "READ
    ONLY" stamp.
-   Future date shows "Not yet --- this day is ahead" and a lock
    illustration.

### Journey

-   Large "1,509 days" headline.
-   Contribution grid as the main visual.
-   A small note explaining the grey historical baseline and orange
    upcoming days.
-   Milestone callouts styled like editorial pull quotes or stamped
    labels.

### Companion

-   Full-screen in-app moment or bottom-sheet/overlay, not an
    operating-system overlay.
-   Character occupies a meaningful but not obstructive portion of the
    screen.
-   Speech bubble contains one short message and one clear next step.
-   Chat input and microphone control are secondary to the conversation.
-   Always include a visible close/dismiss control.

## 8. Motion and feedback

-   Cell completion: brief fill/scale transition (150--220 ms).
-   Save confirmation: small checkmark or "Saved" label.
-   Companion: short idle loop; avoid constant movement.
-   Use reduced-motion settings to disable non-essential animation.
-   No flashing, rapid pulsing, or guilt-inducing countdowns.

## 9. Voice and microcopy

Tone: warm, clear, direct, a little witty. Never shame the user.

Examples: - Morning: "Good morning. Pick one thing worth getting better
at today." - Evening: "You don't need a perfect day. Give your effort a
place in the record." - 22:00 reminder: "Quick check-in: have you
recorded today's practice or reflection?" - Companion: "Hey, pause a
second. What got in the way today? Let's choose one small next step." -
Saved: "Recorded. One more day, one more mark." - Locked past date:
"This page is part of your history. You can revisit it, but not rewrite
it." - Locked future date: "Not yet. This day is still ahead."

Messages should be varied and personalised only using information the
user has chosen to provide.

## 10. Flutter implementation notes

-   Build tokens as ThemeExtension/design constants: colours, spacing,
    typography, radii, borders, shadows.
-   Create reusable widgets for `SkillCard`, `MinuteStepper`,
    `StarRating`, `ReflectionEditor`, `ContributionGrid`,
    `CalendarDayCell`, and `CompanionBubble`.
-   Use semantic labels for all pixel cells and stars.
-   Ensure touch targets remain large even when visuals are small.
-   Keep layouts responsive and test on compact Android devices and
    iPhones.
-   Use Rive/Lottie for companion animation; keep the rest of the
    interface native Flutter widgets for performance and accessibility.
-   Use local fonts bundled with the app only when licensing permits.

## 11. Visual acceptance checklist

-   [ ] Orange, black, and paper-white palette is consistent.
-   [ ] Editorial display typography is used sparingly and
    intentionally.
-   [ ] Pixel grid looks crisp at multiple screen densities.
-   [ ] Hand-drawn accents add personality without reducing clarity.
-   [ ] Historical and future dates are visually distinct and labelled.
-   [ ] The 1,509-cell grid remains usable on a narrow phone.
-   [ ] All controls are accessible without relying on colour alone.
-   [ ] Reduced-motion mode is supported.
-   [ ] Companion feels motivating, never punitive.
