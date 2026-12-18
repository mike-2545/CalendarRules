# eisy-ui typed configuration — technical notes

**For everyday configuration, use [Getting started](getting-started.md) and [Configuration reference](configuration-reference.md).** This document records platform integration details rather than user instructions.

CalendarRules publishes its typed configuration through eisy-ui's Polyglot interface (`customtypedparams`), receives complete `CUSTOMTYPEDDATA` submissions, and stores validated data through the supported custom-data mechanism.

The current eisy-ui form requires compatibility `STRING` fields for some numeric and Boolean values; CalendarRules validates typed values strictly after submission rather than assuming they are valid. Users enter text such as `true`, `false`, `1`, `2`, and `4`.

## Actual native behavior

- A Google Calendar ID must be entered for each selected calendar. This is **not** a Google OAuth Client ID or an API secret.
- Every enabled rule applies to all selected calendars; per-rule calendar selection is not supported.
- Matching can use `title` or `location`, with `contains`, `exact`, `starts_with`, and `ends_with`.
- Offsets are limited to -1440 through +1440 minutes. Cancelled and all-day events are ignored.
- Invalid, partial, duplicate, or out-of-range configuration is withheld; incompatible cached schedules are not trusted after a change.
- `Upcoming events shown` is limited to 5 or 10 and does **not** change the number of events evaluated.
- `Show event titles` is an explicit authenticated-notice privacy opt-in; locations are not intended for display in notices.

## Separate status and safety checks

A Connected controller `ST` indicates communication with Polyglot, not Google authorization or permission to change IoX variables. Google synchronization, trusted schedule/cache, configured target type-2 read validation, API access grant, and observed short polling are separately checked. Native store mode uses **enabled rules** as the owner's intended mapping; it does **not** require the supervised home-mode activation marker.

`Configuration → Refresh` reloads the form. A Google Calendar node's `Refresh Now` command requests a Google refresh through the bounded worker. Sanitized eisy-ui notices show schedule trust and activity. See [Troubleshooting](troubleshooting.md).

The native cache is in `persist/calendarrules`. Versions through 0.4.15 required owner-private `0700/0600`, which conflicted with UD's platform-managed backup access on affected installations. Version 0.4.16 added strict support for either the legacy policy or a coherent platform-managed `0770/0660` policy after owner, inherited authorized-GID, type, path, symlink and native FreeBSD ACL checks. Version 0.4.17 securely provisions a missing immediate `persist` child on a fresh native installation after validating the plugin home and verifying native group inheritance. Atomic replacement never assigns a group explicitly. Native acceptance proved exact CalendarRules cache inclusion in an eisy-ui backup, but operators should still inspect their own skipped-file report because backup completion alone does not prove inclusion. See [Issue #17](https://github.com/mike-2545/CalendarRules/issues/17).

## Developer reference

See `plugin/eisy_google_calendar/ui_configuration.py` for the actual typed field schema, `plugin/eisy_google_calendar/validation.py` for rule validation, `plugin/controller.py` for notices/short polling, and `plugin/main.py` for native-store runtime initialization.

A complete list of user fields and examples is in the [configuration reference](configuration-reference.md).
