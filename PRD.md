# Product Requirements Document --- Personal Growth Tracker

**Status:** Draft\
**Platform:** Android and iOS\
**Client:** Flutter\
**Backend:** Supabase\
**Primary user:** One individual (with a schema that can safely support
more users later)

## 1. Product summary

A private personal-development application for adding skills, logging
daily practice time and self-ratings, writing daily reflections,
reviewing progress in a calendar, and receiving scheduled encouragement
from an AI-powered animated companion.

The app combines the clarity of a habit tracker with the intimacy of a
personal journal. Its visual identity is pixel-inspired orange, black,
and white, with editorial typography and hand-drawn details.

## 2. Goals

-   Make it easy to record practice for each skill every day.
-   Prevent duplicate entries for the same skill on the same date.
-   Keep reflections and practice history easy to browse.
-   Make past and future dates view-only; today's date is the only
    writable date.
-   Show a 1,509-day visual journey, initially with 1,022 completed
    historical cells.
-   Deliver timely, personalised motivation without becoming intrusive.
-   Keep data private, durable, exportable, and scalable over a
    lifetime.

## 3. Non-goals for the first release

-   Social feeds, public profiles, followers, or leaderboards.
-   Multi-user collaboration.
-   Automatic detection of whether a person truly practised.
-   Medical, therapeutic, or mental-health diagnosis.
-   An animated character that overlays other apps or bypasses
    operating-system restrictions.
-   Unlimited free-form AI access without usage limits.

## 4. Personas and primary use case

**Primary persona:** A person building skills over years who wants a
single reliable place to record effort, assess quality, and reflect.

**Daily journey:** 1. Receive a short 07:50 morning message. 2. Open the
app and see active skills and today's progress. 3. Add practice time and
a 1--5 star self-rating for a skill. 4. Optionally write a daily
reflection. 5. Review the day, week, calendar, and long-term progress.
6. Receive an 18:00 encouragement. 7. If there is no update by 22:00,
receive a check-in notification. 8. If still unacknowledged or
incomplete at 22:30, see the companion in-app when the app is open, or
receive a notification that opens the companion.

## 5. Functional requirements

### FR-01 --- Authentication and profile

-   Sign in securely.
-   Store display preferences, timezone, notification preferences, and
    companion preferences.
-   Support account deletion and export.

**Acceptance:** A user's data is accessible only to that authenticated
user.

### FR-02 --- Skill management

-   Create a skill with a name.
-   Optional description, category, icon/colour, and active/archived
    status.
-   View, rename, archive, and reactivate skills.
-   Archiving a skill must preserve all its history.

**Acceptance:** Archived skills remain visible in historical records but
are excluded from the default active-skill list.

### FR-03 --- Daily skill practice

For each active skill: - Provide a clear time-entry control (a tappable
time field/stepper or "+ minutes" control; not a literal keyboard space
bar). - Record duration in minutes. - Record a self-rating from 1 to 5
stars. - Optional note. - Maximum one record per skill per local
calendar day. - Only today's record can be created or changed; past and
future dates are view-only.

**Acceptance:** The database rejects a second record for the same user,
skill, and local date. UI shows a friendly "Already logged today" state.

### FR-04 --- Daily reflection

-   Provide one journal/reflection entry per day.
-   Support create and update for today only.
-   Past reflections can be opened and read but not edited.
-   Future dates show an empty, locked state.
-   Autosave or explicit save must clearly communicate whether data is
    saved.

**Acceptance:** A reflection is tied to one local date and cannot be
edited outside that date.

### FR-05 --- Calendar

-   Month calendar with visual indicators for practice and reflection.
-   Selecting a past date opens its skill records and reflection in
    read-only mode.
-   Selecting today opens the editable daily view.
-   Selecting a future date displays a locked preview.
-   Provide a list/day detail view for accessibility and small screens.

**Acceptance:** Date permissions are consistent across calendar, skill
details, and reflection screens.

### FR-06 --- Weekly tracking and summaries

-   Weekly view of each skill's logged minutes and ratings.
-   Show total minutes, number of practice days, average rating, and
    daily entries.
-   Do not treat a missing entry as a zero rating.
-   Week boundaries follow the user's locale or configurable preference.

### FR-07 --- 1,509-day progress grid

-   Display exactly 1,509 small square cells in a
    GitHub-contribution-style grid.
-   Initial baseline: 1,022 completed historical cells in grey.
-   Remaining 487 cells represent upcoming days/rest days in orange.
-   As each date arrives, its cell becomes today's cell; once the user
    records a qualifying update, it changes to the completed state.
-   Include a legend and accessible labels; do not rely on colour alone.
-   Tapping a cell opens the corresponding day if that date is in the
    supported range.

**Open product decision:** The start date for the 1,509-day sequence is
not yet specified. The 1,022 grey cells must be imported as a visual
baseline and must not be represented as verified historical practice
logs unless the user supplies that history.

**Suggested completion rule:** A day is complete if it contains at least
one skill practice record or a saved daily reflection. This should be
configurable.

### FR-08 --- Notifications

Default local-time schedule: - 07:50: morning personal-development
message. - 18:00: evening motivational message. - 22:00: missing-update
reminder, only if no qualifying update exists. - 22:30: companion
follow-up if the 22:00 reminder was not acknowledged or the day remains
incomplete.

Requirements: - Ask for notification permission contextually. - Allow
each reminder to be disabled and its time changed. - Respect quiet hours
and device notification settings. - Messages should vary and avoid
repetitive generic slogans. - Avoid sending the 22:00 reminder if the
user has already logged an update. - Deduplicate scheduled
notifications.

**Acceptance:** The server and app use the same timezone and completion
definition.

### FR-09 --- Animated AI companion

-   A friendly animated girl character appears in an in-app
    overlay/screen at 22:30 when eligible.
-   Character can speak a short motivational message and invite the user
    to respond.
-   Text chat is mandatory fallback; voice chat is optional.
-   Conversation should consider only user-approved context.
-   Companion tone: warm, witty, direct, encouraging; never humiliating,
    threatening, or manipulative.
-   Provide dismiss, snooze, mute, and disable controls.

**Platform constraint:** iOS and Android do not generally allow an app
to force a custom animated overlay over other apps or over the lock
screen. If the app is not foregrounded, send a notification and open the
companion when tapped. This is the supported product behaviour.

### FR-10 --- Data export

-   Export skills, practice entries, reflections, and settings in a
    portable format (CSV/JSON).
-   Clearly explain what is included.
-   Provide a user-initiated export and account deletion flow.

## 6. Screen inventory

1.  **Home / Today:** date, greeting, active skills, today's logging
    status, reflection shortcut, progress summary.
2.  **Skills:** active and archived skills; add/edit/archive.
3.  **Skill detail:** weekly minutes, ratings, history, today's entry
    control.
4.  **Daily log:** minutes, star rating, optional note.
5.  **Reflection:** daily journal editor and read-only history.
6.  **Calendar:** month grid and selected-day details.
7.  **Journey:** 1,509-cell contribution grid, legend, milestone
    summary.
8.  **Companion:** animated character, chat transcript, voice controls.
9.  **Settings:** timezone, reminder times, notification permissions,
    companion settings, privacy, export, account.

## 7. Data model overview

  -------------------------------------------------------------------------------
  Table                        Purpose                    Key fields
  ---------------------------- -------------------------- -----------------------
  `profiles`                   User preferences           `id`, `timezone`,
                                                          `created_at`

  `skills`                     User's skills              `id`, `user_id`,
                                                          `name`, `description`,
                                                          `is_archived`

  `skill_entries`              One skill practice per day `id`, `user_id`,
                                                          `skill_id`,
                                                          `local_date`,
                                                          `minutes`, `rating`,
                                                          `note`

  `daily_reflections`          One reflection per day     `id`, `user_id`,
                                                          `local_date`, `body`

  `notification_preferences`   Reminder schedule and      `user_id`, reminder
                               toggles                    settings

  `notification_events`        Delivery/acknowledgement   `id`, `user_id`,
                               audit                      `local_date`, `kind`,
                                                          `status`

  `journey_baselines`          Imported historical grid   `user_id`,
                               state                      `start_date`,
                                                          `completed_days`,
                                                          `total_days`, `source`

  `companion_conversations`    Optional chat metadata     `id`, `user_id`,
                                                          timestamps

  `companion_messages`         Optional message history   `id`,
                                                          `conversation_id`,
                                                          `role`, `content`
  -------------------------------------------------------------------------------

Use UUID primary keys, UTC timestamps, foreign keys, indexes, and RLS.
Unique constraints: `(user_id, skill_id, local_date)` for skill entries
and `(user_id, local_date)` for reflections.

## 8. Business rules

-   "Today" is calculated from the profile's IANA timezone.
-   Only today's skill entry and reflection can be written.
-   Past/future records are read-only.
-   An archived skill cannot receive a new entry unless reactivated.
-   One skill can have one entry per date; different skills can each
    have an entry on the same date.
-   Missing activity is not the same as a zero-minute entry.
-   The 22:00 check-in is suppressed if at least one qualifying update
    exists.
-   Notification delivery is best-effort and subject to OS
    permissions/connectivity.
-   Historical baseline cells are not proof of detailed activity unless
    imported from actual records.

## 9. Non-functional requirements

-   **Privacy:** RLS on all user-owned data; no client-side service-role
    keys.
-   **Reliability:** database uniqueness and server validation; retries
    must be idempotent.
-   **Performance:** calendar and grid queries should be indexed and
    paginated where necessary.
-   **Accessibility:** semantic labels, large text, adequate contrast,
    reduced motion.
-   **Offline:** allow safe local drafts; reconcile with server without
    duplicating entries.
-   **Maintainability:** migrations, automated tests, typed models,
    environment separation.
-   **Scalability:** per-user partitioning is not required initially;
    index by user/date and monitor growth before adding complexity.

## 10. Analytics and success measures

Private, opt-in product metrics only: - Percentage of days with a
qualifying update. - Practice minutes by skill and week. - Average
self-rating by skill over time. - Reflection frequency. - Reminder
acknowledgement and disable rates.

Do not optimise for notification volume or guilt-driven engagement.

## 11. Risks and mitigations

  -----------------------------------------------------------------------
  Risk                                Mitigation
  ----------------------------------- -----------------------------------
  OS blocks notifications             Explain permissions; show in-app
                                      reminder centre

  App cannot pop over other apps      Push notification deep-link to
                                      companion

  Timezone changes distort dates      Persist local dates; never
                                      recalculate historical dates
                                      silently

  Duplicate practice entries          PostgreSQL unique constraint and
                                      idempotent writes

  AI gives harsh or inappropriate     Constrained tone, safety checks,
  advice                              user controls, report option

  Lifetime data loss                  Automated backups, export, restore
                                      tests

  1,022 baseline lacks date range     Require start date or label it as
                                      undated baseline
  -----------------------------------------------------------------------

## 12. Release plan

**MVP:** Auth, skills, daily practice, reflection, calendar, strict date
locking, 1,509 grid, basic reminders, export.

**Release 2:** Animated companion, AI text conversation, notification
acknowledgement logic.

**Release 3:** Voice conversation, richer analytics, optional
personalised message generation.

## 13. Open decisions before implementation

1.  What calendar date does the first of the 1,509 cells represent?
2.  Should a day count as completed after a skill entry, a reflection,
    or both?
3.  Should the 22:30 companion appear only when there is no update, or
    whenever the 22:00 reminder is ignored?
4.  Should the companion use voice by default, or start with text and
    optional voice?
5.  Should users be able to correct a past entry through a clearly
    audited admin/correction flow, or must history remain permanently
    immutable?
