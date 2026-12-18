# Issue #17 release resolution — proposed GitHub update

This text is prepared for operator review before posting to [issue #17](https://github.com/mike-2545/CalendarRules/issues/17).

## Resolution delivered in v0.4.16 and v0.4.17

Version 0.4.16 added strict compatibility with UD-managed group-private persistence:

- accept only coherent legacy `0700/0600` or platform-managed `0770/0660` policies;
- derive the authorized GID from the validated platform directory and require native inheritance;
- validate owner, GID, exact modes, regular types, containment, path identity, symlinks and native FreeBSD NFSv4 ACL triviality;
- preserve atomic replacement, file/directory fsync, cache checksum validation and post-replacement metadata validation;
- never use `chown` or `fchown` and never grant other-user access;
- report Google synchronization, trusted in-memory scheduling and persistent-cache health independently, including the last verified persistent save;
- provide bounded, sanitized cached-event inspection without exposing provider identifiers, locations, credentials or raw responses.

Version 0.4.17 corrected the remaining fresh-install case: when the native platform has not created the immediate `persist` child, CalendarRules validates the plugin home, creates only that child through no-follow directory operations, verifies inherited ownership/GID/mode/native ACL and proceeds with the same fail-closed cache policy. Unexpected existing metadata, races, substitutions and symlinks are rejected.

## Native evidence

- FreeBSD hardware probing verified native inherited group ownership without service-account membership and native ACL triviality before and after `fchmod`/`fsync`.
- Fresh native installation created the protected persistence tree without manual directory or permission changes.
- Three independent native verifier executions passed all 14 checks, including SDK/OAuth integrity, package integrity, path safety, ownership, inherited GID, modes, native ACLs and cache-envelope integrity.
- All 37 installed package entries matched the reviewed v0.4.17 manifest.
- Same-slot reinstall retained the persistence tree and completed another verified save.
- A native eisy-ui backup contained the exact CalendarRules cache entry; its SHA-256 matched the contemporaneous live cache.
- Scheduled ON/OFF acceptance using an isolated test variable passed.
- Native rollback to v0.4.16 Standard retained a trusted persistent cache and completed a verified save.

## Deliberate compatibility boundary

CalendarRules does not silently migrate an already-valid legacy `0700/0600` tree. It preserves that policy without weakening it. New platform-managed trees use `0770/0660`. Operators with retained legacy trees should inspect their own skipped-file report and archive contents; successful backup completion alone is not proof of inclusion.

## Limitations retained

- Forced-offline restart recovery was not tested on native hardware because no supported plugin-specific network-isolation mechanism was available.
- A complete eisy-ui system-backup restore was not performed.
- The transient cache-restoration notice was not independently captured before the immediate Google refresh during reinstall.
- The ordinary customer update notification and installation path subsequently passed from v0.4.16 Standard Perpetual to v0.4.17. eisy-ui displayed an HTTP 504 even though the update completed successfully; its cause remains unconfirmed.

Subject to operator review, the permission-policy, operator-communication, fresh-install provisioning and native backup-inclusion objectives of issue #17 are satisfied by CalendarRules v0.4.17. The limitations above should remain documented rather than inferred as passed.
