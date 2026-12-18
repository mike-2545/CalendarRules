# CalendarRules 0.4.15 maintenance acceptance

**Status:** historical acceptance record. Version 0.4.15 was accepted, released and later superseded by the persistence maintenance releases.

## Scope

This maintenance release addresses only the customer-reported `udi_interface` 3.4.10 startup compatibility defect. It does not change scheduling, Google OAuth credentials, IoX variable validation or writes, cache permissions, plugin-store identity, pricing or licensing. Backup issue #17 remains separate.

## Review contract

- Runtime and non-importing preflight checks explicitly allow only SDK versions 3.4.9 and 3.4.10.
- Each version is mapped to the reviewed UD `oauth.py` Git blob `743b5e5fc0c2214c17e1d00e00b79d8a22ddd447`; equal hashes reflect byte-identical source, not an open-ended approval.
- New installs pin exactly `udi_interface==3.4.10`.
- Unsupported versions and modified, missing, unreadable or symlinked SDK source remain blocked.
- Compatibility notices disclose no source paths, hashes, credentials, tokens or provider data.

## Local release checks

1. Run the focused SDK, startup, notice, release metadata and package tests.
2. Run the full regression suite on Linux with no network or controller access.
3. Build the store archive twice from the same clean reviewed commit and require byte-identical ZIP and manifest output.
4. Record the source commit, archive SHA-256 and manifest SHA-256 in the pull request.

## Isolated eisy acceptance

1. Preserve a verified backup and the known-good v0.4.14 archive. Use a non-production eisy, calendar and type-2 state variable.
2. Fresh-install v0.4.15 and confirm the final imported SDK is approved 3.4.10 after all installer steps and after restart.
3. Confirm existing Google authorization or a test authorization is consumed without exposing credentials, then obtain a trusted schedule.
4. Verify the configured test variable is readable and completes a scheduled ON and OFF transition with write/readback confirmation.
5. Reinstall over v0.4.14 and confirm authorization, configuration and trusted cache persistence without changing plugin identity.
6. In a synthetic or disposable environment, verify an unsupported version and modified OAuth source remain blocked with the compatibility notice and no Google, scheduling or IoX activity.

This plan was completed under operator control before promotion.

## Completed outcome

Ryehill native acceptance verified SDK 3.4.10, the approved OAuth source, exact installed-package integrity, preserved configuration and Google authorization, trusted synchronization, scheduled ON/OFF transitions, write/readback, restart persistence and same-slot update behavior. Unsupported, missing, modified and symlinked SDK-source cases remained covered by fail-closed regression tests. Issue #17 remained intentionally separate for v0.4.16.
