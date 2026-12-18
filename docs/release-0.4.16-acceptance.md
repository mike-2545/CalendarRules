# CalendarRules 0.4.16 maintenance acceptance

**Status:** historical acceptance record. Version 0.4.16 was accepted and commercially released, then superseded by v0.4.17's fresh-install provisioning correction.

## Scope

This release remediates issue #17: UD-managed native plugin persistence uses group-private `0770/0660` permissions, while earlier CalendarRules releases required owner-only `0700/0600`. It also corrects the separate defect that hid persistent-cache failures behind a successful Google refresh notice.

It does not change calendar matching, scheduling, IoX variable safety, OAuth credentials, the reviewed SDK allowlist or public store settings. The installation dependency remains pinned to `udi_interface==3.4.10`; runtime and preflight validation remain limited to reviewed 3.4.9 and 3.4.10 OAuth source.

## Review contract

- Accept only coherent `0700/0600` or `0770/0660` cache directory/file policies.
- For group-private native persistence, derive the authorized GID from the validated platform-created `persist` directory, require native inheritance on every temporary file and never use `chown` or `fchown`.
- Reject wrong owners, wrong groups, world access, mixed policies, unsafe types, symlinks, paths outside the managed root and nontrivial FreeBSD ACLs.
- Preserve checksum validation, atomic replacement, fsync and post-write metadata validation.
- Keep Google refresh time, in-memory schedule trust and persistent-cache health independent.
- Record a persistent-save timestamp only after the replacement is verified.
- Never expose paths, raw exceptions, OAuth data, provider IDs or private event content in health notices or logs.
- Keep the optional event-inspection command read-only, in-memory-only, bounded and independent of persistence and scheduling; titles remain governed by the existing privacy opt-in.

## Native FreeBSD probe record

On December 16, 2026, a single disposable file was created on Ryehill under the live slot 8 service credentials (UID 1020, GID/groups 1002). The validated platform persist GID was derived dynamically as 349. The file inherited UID 1020 and GID 349 with mode `0660`; it remained a regular file with a native-trivial NFSv4 ACL both immediately after creation and after `fchmod`/`fsync`. The existing cache was unchanged and both probe attempts reported successful cleanup.

FreeBSD 14.5 exposes ACL triviality through `acl_get_fd_np(..., ACL_TYPE_NFS4)` and `acl_is_trivial_np()`. CalendarRules uses that native result rather than interpreting nonempty `getfacl` output; the standard mode-derived owner/group/everyone entries are not treated as expanded calendar-content access.

## Completed outcome

Ryehill native acceptance verified platform-managed inherited-group persistence, exact `0770/0770/0660` modes, native ACL validation, atomic replacement, independent Google/memory/cache health, sanitized cached-event inspection, scheduled ON/OFF behavior, same-slot update preservation and exact eisy-ui backup inclusion. The accepted archive was promoted commercially without changing SDK/OAuth, scheduling, IoX safety, pricing or plugin identity.

Forced-offline restart recovery was not tested on native hardware because no supported plugin-specific network isolation mechanism was available. A controller-wide firewall or unrelated-plugin outage was not justified for this maintenance release.

## Historical isolated-acceptance plan

1. Preserve a checksum-verified pre-update cache export and known-good rollback package.
2. Confirm the installed service account, `persist` owner/group/modes and trivial ACL baseline without changing them manually.
3. Install the candidate through the supported native path and confirm a Google refresh updates both the in-memory schedule and the `0770/0660` cache.
4. Confirm the cache timestamp and checksum change only after a verified save and that the operator notice reports the separate Google, memory and persistence states.
5. In an isolated environment, make Google unavailable, restart and confirm a fresh compatible cache restores safely while stale, corrupt, wrong-owner, wrong-group, unsafe-mode and symlinked caches fail closed.
6. Create an eisy-ui backup, inspect the skipped-file report and independently prove the CalendarRules cache is present in the archive. Backup completion alone is insufficient.
7. Restore only on a disposable controller or slot and confirm configuration, OAuth integration and cache integrity without touching production equipment.

This plan was completed under operator control before promotion, except for the explicitly documented forced-offline restart scenario.
