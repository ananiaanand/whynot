# Agent Guide --- Personal Growth Tracker

## 1. Mission

Build and maintain a private, dependable personal-development tracker
for one person, using **Flutter** for the mobile app and **Supabase**
for authentication, database, storage, and server-side automation.

The product should make daily skill practice measurable without turning
reflection into a burden. It should feel like a motivating editorial
journal: pixel-inspired, orange/black/white, tactile, and human.

## 2. Product principles

1.  **Trust the record.** Never silently alter, duplicate, or fabricate
    a practice entry.
2.  **One skill, one entry, one calendar day.** Enforce this in the
    database, not only in the UI.
3.  **Date boundaries are strict.** Only the current local day can be
    created or edited. Past and future dates are read-only.
4.  **Private by default.** A user's records must never be visible to
    another user.
5.  **Graceful motivation.** Reminders should encourage, not shame.
    Never insult, guilt, or make unsupported assumptions about the
    user's effort.
6.  **User control.** Notifications, voice, character animations, and AI
    features must be configurable and disableable.
7.  **Long-term durability.** Use stable IDs, UTC timestamps, explicit
    local dates, migrations, backups, and export options.

## 3. Technology and architecture

-   Client: Flutter, Dart, Material 3 foundations with a custom design
    system.
-   Backend: Supabase Auth, PostgreSQL, Row Level Security (RLS), Edge
    Functions, and scheduled jobs.
-   Notifications: Firebase Cloud Messaging (FCM) or an equivalent
    Flutter-supported push provider; local notifications for reliable
    on-device scheduled reminders where appropriate.
-   AI: call the chosen model through a Supabase Edge Function. Keep
    provider keys on the server. Do not ship secrets in the app.
-   Voice: speech-to-text and text-to-speech behind an abstraction so
    providers can be changed.
-   Animation: Rive or Lottie for the companion, with reduced-motion and
    static fallbacks.

Keep the Flutter app in layers: - `features/skills` -
`features/daily_log` - `features/reflections` - `features/calendar` -
`features/progress` - `features/companion` - `features/notifications` -
`core/design_system` - `core/data` - `core/auth` - `core/routing`

Use repositories between UI and Supabase. Keep business rules out of
widgets.

## 4. Core data rules

### Skill practice

-   A skill has a stable UUID, name, optional description/category/icon,
    active state, and created timestamp.
-   A practice record belongs to one skill and one user-local calendar
    date.
-   Fields: minutes practiced (integer, minimum 0; normally require at
    least 1 to count as practice), rating (integer 1--5), optional short
    note, local date, created/updated timestamps.
-   Unique constraint: `(user_id, skill_id, local_date)`.
-   The client must handle duplicate-entry conflicts clearly.
-   Only the current local date is writable. Enforce this in a trusted
    database function or server-side operation as well as in the UI. Do
    not rely on the device clock alone.
-   Past and future records are read-only. A correction workflow, if
    ever added, must be explicit and audited; do not silently enable
    editing.

### Daily reflection

-   One reflection per user per local date.
-   Reflection may be empty until saved; use upsert only for today's
    date.
-   Past and future reflections are read-only.
-   Keep the reflection separate from skill practice so journaling does
    not require a skill entry.

### Timezone

-   Store timestamps in UTC (`timestamptz`).
-   Store the user's IANA timezone, initially `Asia/Kolkata` if that is
    the user's chosen timezone; do not hard-code it for all users.
-   Store `local_date` as a PostgreSQL `date`, calculated using the
    user's configured timezone.
-   Handle daylight-saving changes and timezone changes deliberately. A
    timezone change must not rewrite historical `local_date` values.

### 1,509-day grid

-   Render exactly 1,509 cells.
-   Initial state requested: 1,022 historical completed cells and 487
    remaining cells.
-   Treat the initial 1,022 as an explicit imported baseline, not as
    invented practice logs. Store baseline metadata (start date, source,
    import timestamp, and status) separately from daily practice
    records.
-   The remaining cells represent future days/rest days until their
    dates arrive. At the start of each new day, that date becomes the
    current day and can be completed through the normal daily workflow.
-   Do not mark a day complete merely because time passed. Define
    completion as at least one valid skill practice record OR a saved
    daily reflection; make this rule configurable.
-   If the user intended the 1,022 grey cells to mean a different
    historical range, ask for the start date before importing. Do not
    infer it from the count.

## 5. Reminder and companion behaviour

Default reminder schedule (user-local timezone; editable in Settings): -
07:50 --- morning personal-development message. - 18:00 --- evening
encouragement. - 22:00 --- check-in reminder if today's activity is
still missing. - 22:30 --- companion prompt if the 22:00 reminder was
not acknowledged or today's activity is still missing, according to the
user's chosen rule.

Define "today has an update" as at least one skill practice record or a
saved daily reflection. Keep this rule consistent across client and
server.

### Important platform limitation

A mobile app generally cannot force an arbitrary animated character to
appear over other apps or on top of the lock screen. At 22:30: - If the
app is foregrounded, show the animated companion overlay/dialog. - If
the app is backgrounded or closed, send a push notification that opens
the companion screen when tapped. - Do not promise an automatic
full-screen pop-up outside the app. Respect Android/iOS notification and
background-execution restrictions.

### Companion conversation

-   The companion may be playful and firm, but must remain kind and
    non-abusive.
-   It should ask what is blocking progress, acknowledge the user's
    answer, and offer one small next action.
-   It must not claim to know what the user is doing unless the user
    says so.
-   Include "not now", mute, and disable controls.
-   Voice conversation requires microphone permission and a visible
    listening state. Provide text chat as fallback.
-   Do not send sensitive journal text to an AI provider unless the user
    has explicitly enabled that feature and understands the data flow.
    Prefer sending only minimal status context (e.g. missing update,
    selected skill) by default.

## 6. Security and privacy

-   Enable RLS on every user-owned table.
-   Policies must scope reads/writes to `auth.uid() = user_id`.
-   Never expose the Supabase service-role key in Flutter.
-   Use Edge Functions for privileged operations, AI calls, notification
    scheduling, and trusted date validation.
-   Validate all input server-side.
-   Keep AI prompts and outputs out of public logs. Redact tokens and
    personal journal content.
-   Provide account deletion and data export.
-   Use encrypted transport; follow platform secure-storage practices
    for session tokens.
-   Add rate limits to AI chat and notification-triggered endpoints.

## 7. Quality requirements

-   Unit-test date locking, day completion, timezone conversion, and
    rating/minute validation.
-   Integration-test RLS, unique constraints, duplicate submissions, and
    scheduled reminder eligibility.
-   Test offline and poor-network states; show pending/error states
    honestly.
-   Test notification permission denial and token refresh.
-   Test small screens, large text, screen readers, reduced motion, and
    light/dark system settings (the product's visual theme can remain
    its chosen palette).
-   Do not lose local drafts if the network fails.
-   Add database migrations for every schema change.
-   Add a backup and restore procedure before launch.

## 8. Suggested implementation order

1.  Authentication and profile/timezone.
2.  Skills CRUD.
3.  Today's skill practice and daily reflection.
4.  Calendar with read-only historical/future dates.
5.  1,509-cell progress grid and baseline import.
6.  Push/local notifications and settings.
7.  Companion animation and text conversation.
8.  Voice conversation and AI personalisation.
9.  Export, backup, accessibility, tests, and release hardening.

## 9. Definition of done

A feature is complete only when its UI, database constraints, RLS, error
states, tests, and documentation agree. A polished screen is not
complete if its data rules can be bypassed.
