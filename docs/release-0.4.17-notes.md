# CalendarRules v0.4.17

CalendarRules v0.4.17 is a focused fresh-install persistence correction for the native Universal Devices eisy-ui plugin.

## What changed

A fresh v0.4.16 installation could successfully authorize Google Calendar, retrieve events and maintain a trusted schedule in memory while leaving the persistent calendar cache unavailable because the immediate protected `persist` directory did not yet exist.

Version 0.4.17 can securely provision that missing immediate directory after validating the plugin home. It verifies native inherited ownership/group, exact modes, path identity and NFSv4 ACL triviality before saving. Existing path-containment, symlink, checksum, atomic-replacement and fail-closed protections remain in place. Persistence failures continue to be reported separately from Google synchronization and trusted in-memory scheduling.

## Native acceptance

- Fresh native persistent-directory creation passed without manual filesystem changes.
- Ownership, inherited group, `0770/0770/0660` modes and native ACL validation passed.
- Three complete native verifier runs passed all 14 checks.
- SDK 3.4.10, approved OAuth source and all 37 installed package entries were verified.
- Same-slot reinstall retained configuration, OAuth authorization, plugin identity and the protected persistence tree.
- A scheduled ON/OFF cycle using an isolated test variable passed.
- Exact CalendarRules cache inclusion in an eisy-ui backup was verified by SHA-256 comparison.
- Native rollback to v0.4.16 Standard retained a trusted persistent cache and completed another verified save.
- The ordinary customer Update badge and **Update to 0.4.17** path passed from v0.4.16 Standard Perpetual, retaining the license, configuration, authorization and verified persistence.

## Availability

CalendarRules v0.4.17 is available in the Universal Devices Plugin Store as:

- Standard free 30-day trial;
- Standard $20 perpetual license, a one-time purchase with no subscription.

The existing CalendarRules NSID is unchanged.

## Known acceptance limits

- Forced-offline restart recovery was not tested on native hardware.
- A complete system-backup restore was not performed.
- eisy-ui displayed an HTTP 504 during the successful ordinary update. The plugin installed and started without retry, restart, reinstall or reauthentication; the warning's cause remains unconfirmed.

## Accepted artifact

`CalendarRules-0.4.17.zip`

SHA-256:

```text
d21477f2e3f68a29c00b8e7930cc3174783eb5ae99f1d94ef078e870ba0113ca
```

Source remains available under the MIT license. Store licensing and pricing are separate from the source license.
