# CalendarRules 0.4.17 fresh-install persistence acceptance

**Status:** native acceptance, commercial Standard availability and the ordinary customer update notification/installation path were completed on December 17, 2026.

## Barn native acceptance record — December 17, 2026

### Confirmed first-start evidence

- The existing Barn installation and calendar configuration were retained by the native v0.4.17 installation.
- Google synchronization succeeded, configured events were evaluated and upcoming rule matches were reported without exposing calendar contents.
- A dedicated test variable was readable and the write gate opened.
- The plugin created `persist`, `persist/calendarrules` and `schedule.calendar-cache.json` without manual filesystem provisioning.
- The two directories used mode `0770`; the cache file used mode `0660`; owner and inherited platform group matched the validated plugin home.
- Native `getfacl` output contained only the normal mode-derived `owner@`, `group@` and `everyone@` entries.
- Repeated persistent saves were verified and Calendar Cache remained Trusted.
- No persistence directory, permission, ownership, configuration or service was manually modified.

### Observed limitations

- The transient startup notice stating that the trusted schedule was restored from persistent cache was not independently observed during same-slot reinstall. Do not claim that notice as captured or treat forced-offline restart recovery as tested.
- eisy-ui displayed an HTTP 504 during the later ordinary commercial update even though installation completed successfully. The warning was dismissed only after installed state was confirmed; its cause remains unconfirmed.

### Completed ordinary commercial update acceptance

- The native Update badge appeared naturally on the Barn v0.4.16 Standard Perpetual installation and advertised v0.4.17.
- The operator used **Update to 0.4.17**; no developer purchase option, reinstall or manual filesystem action was used.
- An HTTP 504 appeared during the request, but the plugin installed and started successfully at 9:27:13 PM EST on December 17, 2026. The operator dismissed the warning without restarting, reinstalling or reauthenticating.
- Version 0.4.17 and the Standard perpetual entitlement were retained together with the existing configuration and Google authorization.
- The refreshed schedule evaluated 214 events and reported 14 upcoming rule matches without exposing event contents.
- The dedicated IoX test variable remained readable, the write gate opened, and the persistent cache was saved and verified at 9:27:15 PM EST.
- This establishes the ordinary customer update-notification and native update path. It does not establish the cause of the HTTP 504 or forced-offline restart recovery.

### Completed native integrity, reinstall and backup acceptance

- Three independent executions of the standalone native verifier each returned `RESULT=PASS` across all 14 checks.
- The checks covered the live service process, Python runtime, SDK 3.4.10, OAuth Git-blob integrity, exact v0.4.17 package manifest, all 37 package entries, path safety, ownership, inherited GID 349, `0770/0770/0660` modes, native libc NFSv4 ACL triviality and cache-envelope/content integrity.
- Native same-slot reinstall retained the plugin root and produced the expected replacement service process followed by another verified persistent save.
- The post-reinstall eisy-ui backup contained the exact CalendarRules cache entry with a SHA-256 matching the contemporaneous live cache. `BACKUP_CACHE_MATCH=PASS` was established using read-only inspection without displaying cache contents.
- A scheduled ON/OFF cycle using a dedicated harmless type-2 state variable completed successfully, including automatic deactivation and final OFF state.
- Native rollback to the accepted v0.4.16 Standard perpetual release retained a trusted persistent cache and completed another verified save.
- These results establish secure fresh-root provisioning, repeated verified saves, same-slot persistence-tree retention, exact installed-package integrity and actual native backup inclusion. They do not independently establish that the transient cache-restoration notice appeared before the immediate Google refresh.

## Defect and scope

A fresh commercial v0.4.16 installation on Barn slot 4 had no `persist` directory. Google authorization, refresh, trusted in-memory scheduling and guarded IoX operation succeeded, but every cache save failed because v0.4.16 validated the managed root before any code could create it. Ryehill acceptance was an in-place update over a tree that already contained `persist`, so it did not exercise this path.

Version 0.4.17 adds only secure missing-root provisioning and bounded persistence failure categories. It does not change Google OAuth, calendar retrieval or matching, scheduling, licensing, the reviewed SDK allowlist, IoX variable handling or write-gate behavior.

## Security contract

- Create only the immediate `persist` child of the validated plugin home.
- Validate the plugin home owner, approved mode, regular directory type, no-symlink path and trivial native ACL before creation.
- Bind creation and permission application to no-follow directory descriptors and revalidate path identity afterward.
- Derive the authorized GID from the plugin home and require native inheritance; never use `chown` or `fchown`.
- Create new platform-managed directories as `0770` and cache files as `0660`.
- Preserve existing valid owner-private `0700/0600` and group-private `0770/0660` trees without migration or metadata reassignment.
- Reject unexpected metadata, mixed directory/file policies, races, substitutions, unsafe types, symlinks and nontrivial ACLs.
- Preserve atomic replacement, file and directory fsync, checksum validation and verified-save timestamps.
- Retain a successfully refreshed schedule only in memory when persistence fails.
- Expose only bounded failure categories; never expose paths, raw exceptions, cache contents, OAuth material or private calendar data.

## Local verification requirements

1. Fresh missing-root creation and verified reload.
2. Existing valid legacy and platform policy compatibility without metadata migration.
3. Exact `0770/0770/0660` new-tree modes.
4. Inherited UID/GID validation without service-account group membership.
5. Initial save, atomic replacement and content-integrity validation.
6. Rejection of wrong owner, GID, mode, ACL, unsafe type and symlink.
7. Rejection of managed-root and cache-directory creation races or substitution.
8. Sanitized failure-category propagation with trusted-memory behavior unchanged.
9. Full regression, privacy/security checks and deterministic package verification.

## Historical native FreeBSD staged acceptance plan

Use a genuinely fresh disposable slot or a fresh installation on an operator-approved non-production eisy. Do not delete or alter Ryehill slot 8's existing persistence tree.

### Stage 1 — preservation and baseline

1. Verify the candidate archive and manifest hashes.
2. Preserve a known-good rollback archive and create a fresh eisy-ui backup.
3. Record that the current native eisy-ui registration exposes no **Persistent Folder** field after inspection of Configuration, Features, Advanced Configuration and Purchase Options. Do not infer a registration defect from the absent legacy field, and do not change **File Support: No files** or any store metadata.
4. Confirm every configured IoX variable's current state and production-program/equipment dependencies. Barn variable 37 is operator-confirmed as dedicated to CalendarRules testing with no production dependencies; any scheduled write still requires explicit acceptance-test authorization.
5. Before first start, establish that the new plugin home exists and its immediate `persist` child does not.
6. Record plugin-home UID, GID, mode, inode and native ACL without displaying configuration or credentials.

### Stage 2 — first native start and initial save

1. Install through the supported native store/developer path without manual filesystem provisioning.
2. Confirm the service account creates exactly the immediate `persist` root.
3. Verify root and cache-directory ownership, inherited authorized GID, `0770/0770` modes, regular types, path containment and native-trivial NFSv4 ACLs.
4. Complete Google authorization/configuration, perform one refresh and verify the first cache file is `0660`, regular, nonsymlinked and content-integrity valid.
5. Confirm Google synchronization, trusted memory and persistent-cache health report independently and that a verified-save timestamp appears.

### Stage 3 — replacement, scheduling and diagnostics

1. Capture cache inode, mtime and SHA-256; refresh once and prove atomic replacement through replacement metadata and successful integrity validation with unchanged security metadata. A changed checksum is not required when the canonical serialized bytes are identical.
2. Complete a harmless scheduled ON/OFF cycle with an untouched control variable.
3. Run `Inspect Cached Events` and prove it causes no refresh, cache change or variable change.
4. Confirm every variable is OFF at completion.

### Stage 4 — reinstall and backup preservation

1. Reinstall the same candidate in place and confirm slot/NSID, configuration and OAuth authorization are retained.
2. Record pre/post root and cache inodes as diagnostic evidence, then verify the logical `persist` tree, retained cache bytes, owner, inherited GID, modes and ACL remain approved. Do not fail solely because a supported installer changed an inode while preserving the exact data and safe metadata.
3. Refresh and verify another persistent save and reload.
4. Create a new eisy-ui backup, inspect skipped-file reporting and prove the exact CalendarRules cache entry is present in `plugins.zip` with a checksum matching the live cache.

Successful native reinstall retention and exact backup inclusion are the authoritative persistence-lifecycle acceptance evidence for the current eisy-ui platform. The legacy publishing field is neither exposed nor required as a separate pass criterion. A reinstall passes only if the persistent data survives, the retained cache reloads successfully, and the live path and filesystem metadata remain safe; inode continuity is diagnostic rather than independently dispositive. Backup inclusion passes only if the archived entry is present and content-identical to the live cache with safe live metadata.

### Stage 5 — fail-closed negative hardware probe

Use only a disposable test tree created for the acceptance probe, never the live cache. Under the actual service credentials, demonstrate rejection of a symlink, wrong inherited GID, unsafe mode, nontrivial ACL and creation-race/substitution simulation. Confirm cleanup removes only probe-owned disposable objects.

The applicable non-destructive stages passed. Destructive negative cases remained covered by local regression tests rather than modification of the accepted production tree. Forced-offline restart recovery remained blocked because no supported plugin-specific network-isolation mechanism was available.

## Hardware target disposition

A genuinely fresh Ryehill installation is not currently practical without either registering the same plugin identity in a second slot or deleting/replacing slot 8's accepted persistence tree. Neither action is part of this release. A disposable filesystem probe can supplement testing but cannot replace a native installation lifecycle test.

The controlled Barn installation supplied the genuine missing-root condition without deleting or altering Ryehill's accepted persistence tree. Its dedicated test variable had no production program or equipment dependencies, and the scheduled ON/OFF test completed under explicit operator authorization.

## Rollback

1. Stop acceptance activity and retain all logs and metadata; do not delete the v0.4.17-created persistence tree.
2. Revalidate the retained exact v0.4.16 rollback archive.
3. Use the supported native **Reinstall Here** path on the same slot and NSID.
4. Confirm configuration, OAuth authorization and licensing remain present without reauthentication or store changes.
5. Verify v0.4.16 accepts the retained cache format and `0770/0770/0660` tree, restores or refreshes a trusted schedule, and reports a verified persistent save.
6. Verify owner, inherited GID, modes, native ACL, cache envelope and package manifest. Do not require the cache checksum to change when its canonical content is unchanged.
7. Confirm all authorized test variables are in their approved final states. Any filesystem repair or cache deletion requires a separate investigation and authorization.

**Completed outcome:** Native rollback to v0.4.16 Standard perpetual preserved the validated persistence tree, restored or refreshed a trusted schedule and reported a successful verified save. No manual filesystem repair or cache deletion was required.
