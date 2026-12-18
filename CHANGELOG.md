# Changelog

## 0.4.17 — Fresh-install persistent-root provisioning (released 2026-12-17)

- Securely provision a missing immediate `persist` directory on a genuinely fresh native installation after validating the plugin home owner, mode, path identity and native ACL.
- Derive and verify the inherited platform GID without `chown`, `fchown`, recursive mode changes or permissive fallbacks.
- Preserve existing approved `0700/0600` and `0770/0660` persistence trees without migrating or reassigning their metadata.
- Fail closed on unexpected existing metadata, symlinks, creation races, directory substitution, inherited-GID mismatch or native ACL failure while retaining the trusted schedule in memory.
- Report bounded persistence failure categories without exposing paths, exception text, cache content, OAuth data or calendar data.
- Add fresh-root, existing-root, legacy-policy, race, symlink, diagnostics and verified-reload regressions plus a separate native FreeBSD acceptance plan.
- Preserve the v0.4.16 SDK/OAuth allowlist, scheduling, matching, licensing and IoX write-gate policies unchanged.

**Cause:** v0.4.16 validated the platform-managed `persist` root before creating it. In-place Ryehill acceptance already had that root, while a fresh commercial Barn installation did not. Google refresh and scheduling remained trusted in memory, but every persistent save failed before serialization or atomic replacement.

**Customer impact:** A fresh native installation can now create its missing protected `persist` directory and save the trusted calendar cache. Earlier v0.4.16 fresh installations could synchronize Google and schedule correctly in memory while reporting the persistent cache as unavailable.

**Native acceptance:** Barn fresh-install provisioning, inherited ownership/group, `0770/0770/0660` modes, native NFSv4 ACL validation, three complete 14-check verifier runs, all 37 installed package hashes, same-slot reinstall, exact eisy-ui backup inclusion, a scheduled ON/OFF cycle using an isolated test variable, and rollback to v0.4.16 Standard were verified. Configuration, OAuth authorization, NSID and scheduling safeguards were preserved. Forced-offline restart recovery was not tested and must not be inferred from this acceptance.

**Commercial update acceptance:** A normal Barn customer installation running v0.4.16 Standard Perpetual received the native v0.4.17 Update badge and completed **Update to 0.4.17** on December 17, 2026. The perpetual entitlement, configuration and authorization were retained; Google evaluation, IoX readability, the write gate and a verified persistent save all recovered without restart, reinstall or reauthentication. eisy-ui displayed an HTTP 504 during the update even though installation completed successfully. This recurring warning is recorded separately; its cause remains unconfirmed.

**Release artifact:** `CalendarRules-0.4.17.zip`, SHA-256 `d21477f2e3f68a29c00b8e7930cc3174783eb5ae99f1d94ef078e870ba0113ca`.

## 0.4.16 — Platform-compatible cache persistence (released; superseded by 0.4.17)

- Accept only the legacy owner-private `0700/0600` cache policy or UD's platform-managed group-private `0770/0660` policy, with strict owner, inherited authorized-GID, file-type, symlink, path and native FreeBSD ACL validation.
- Preserve atomic cache replacement while revalidating the natively inherited authorized group and exact group-private modes, without `chown` or `fchown`.
- Report Google synchronization, in-memory schedule trust and persistent-cache health independently, including the last verified persistent save time.
- Surface a sanitized warning when a refresh succeeds in memory but persistent storage fails.
- Add a separately reviewable, bounded in-memory event diagnostic command that never fetches, writes, or exposes provider/calendar identifiers; titles remain opt-in.
- Keep the reviewed `udi_interface==3.4.10` installation pin and exact 3.4.9/3.4.10 runtime OAuth-source allowlist unchanged.

**Scope:** Issue #17 cache persistence and operator health reporting. No scheduling, IoX variable, OAuth credential or public-store behavior changes.

**Native acceptance:** Ryehill verified platform-managed inherited-group persistence, atomic replacement, independent Google/memory/cache health, sanitized event inspection, scheduled ON/OFF behavior, same-slot update preservation and exact eisy-ui backup inclusion. The accepted implementation deliberately did not perform a controller-wide forced network outage; offline restart recovery was not tested on native hardware.

## 0.4.15 — `udi_interface` 3.4.10 compatibility (released; superseded)

- Accept only explicitly reviewed `udi_interface` 3.4.9 and 3.4.10 runtimes, with the verified OAuth Git blob recorded separately for each allowlisted version.
- Pin new installations to exactly `udi_interface==3.4.10` while retaining verified 3.4.9 runtime compatibility for existing installations and controlled rollback.
- Keep modified, missing, symlinked and unsupported SDK sources fail-closed in both runtime and non-importing preflight validation.
- Replace the obsolete offline-milestone notice with a non-sensitive compatibility diagnostic and report calendar activity as unavailable when SDK validation prevents schedule evaluation.
- Add focused compatibility, first-install, notice, release metadata and deterministic packaging regressions.

**Scope:** SDK compatibility only. No scheduling, IoX variable, OAuth credential, cache-permission or store-setting behavior changes. Issue #17 remained separate for v0.4.16.

**Native acceptance:** Ryehill verified SDK 3.4.10, OAuth source integrity, exact package installation, preserved configuration/authorization, trusted synchronization, scheduled ON/OFF transitions and restart persistence. The release retained fail-closed handling for unsupported or modified SDK sources.

## Historical investigation — eisy-ui backup permission compatibility

- UD clarified that backup-eligible plugin files must have group read/write permission (recommended 0770) and that newer eisy-ui backups may skip unreadable files while reporting omissions.
- CalendarRules currently creates a 0700 directory and 0600 JSON cache files; group ownership, inherited ACLs and atomic replacement need a reviewed migration.
- Early backups completed after a platform update, but completion alone did not establish cache inclusion. Later v0.4.16 and v0.4.17 native acceptance proved exact cache inclusion by comparing the archived and live SHA-256 values. Track the preserved investigation in [Issue #17](https://github.com/mike-2545/CalendarRules/issues/17).
- UD confirmed that enabling Allow API Access requires restarting the plugin; Reinstall installs the latest available release, while newer eisy-ui also offers an Update indicator/button.

**Resolution:** v0.4.16 added the strict platform-compatible group-private policy and independent persistence health. v0.4.17 added secure provisioning when a fresh native installation lacks the immediate `persist` child. Legacy owner-private trees remain accepted without automatic permission migration; operators should verify their own backup skipped-file report and archive contents.

## 0.4.14 — Guarded startup reconciliation (native Beta, 2026-11-15)

- Permit one fully guarded startup reconciliation after the first genuine short-poll callback, instead of waiting for three callbacks before any state-variable update.
- Retain verified, fresh polling for ongoing reconciliation and fail closed if callbacks are missing, late, or duplicated.
- Recheck safe logging, valid trusted schedule, owner IoX authorization, exact configured target IDs, validated type-2 variables, and write/readback safety before operations.
- Improve startup, scheduler and Allow API Access notices so users know what is happening and what actions help.
- Add regressions for no-poll, failed-poll, missed/duplicate poll, restart, and ON/OFF recovery scenarios.

**Live acceptance (Barn eisy, November 15, 2026):** Owner installed native Beta `0.4.14` in the existing Barn CalendarRules installation (slot 2). Screenshots confirm startup notices, Google Calendar node **Connected**, trusted calendar data, configured type-2 variables `32` and `33` readable, and later a successful Google refresh with five events evaluated, two desired ON, the IoX write gate open, and **IoX state write and readback verified**. The startup notice changed to explain that initial reconciliation is available after the first scheduler callback. The later write/readback confirms operational reconciliation, **but the screenshots alone do not prove that a write happened on the first poll** rather than after full cadence verification. No post-0.4.14 backup, complete ON→OFF event cycle, or missed-poll live recovery is established by these screenshots. PR #14 and the 0.4.14 release package PR #15 were merged after regression and security checks; the package build was reproducible. Issue #13 was closed with the merged implementation; first-poll timing and remaining live lifecycle checks are still useful acceptance follow-ups.

## 0.4.13 — Native Beta configuration help update (2026-11-15)

- Add practical help tooltips for every eisy-ui CalendarRules field, including Google Calendar ID, event matching, start/end offsets, rule enablement, existing type-2 state variable ID and privacy controls.
- Correct outdated wording about offline previews and clarify the difference between hourly Google refresh and minute-by-minute cached schedule evaluation.
- Add tests requiring a help description for each configuration field and validating key instructions.
- No changes to scheduling, Google OAuth, IoX communication, cache permissions, or state-variable writing.

**Status:** Published in the UD native Beta Plugin Store and installed on the Barn eisy as `0.4.13` (owner-confirmed November 15, 2026). The Configuration screen visibly shows `?` help icons beside previously undocumented nested rule fields including Friendly rule name, Event match pattern, Match type, Case-sensitive match, existing IoX type-2 variable ID, and Start/End offsets. The 0.4.13 package was built reproducibly (37 ZIP entries) and passed regression, secret-scan, and packaging workflows before release. **Acceptance scope:** visual help-icon presence and reported version are confirmed; individual tooltip text, OAuth persistence, operational write/readback after this update, and a post-0.4.13 system backup have not yet been independently verified. The full scheduling/write and backup acceptance previously completed on 0.4.12 remains recorded below.

## 0.4.12 — Native Beta Store maintenance update (2026-11-15)

- Explain invalid adjusted event intervals when a positive start offset would place the effective start at or after the effective end. A successful Google fetch is reported separately from an untrusted local schedule evaluation.
- Restore the IoX controller Connected (`ST`) driver during the existing one-time post-registration status snapshot to recover a potentially lost initial report.
- Preserve fail-closed schedule evaluation, the trusted cache, IoX target validation, and write/readback behavior.

**Status:** Published to the native eisy-ui Beta Store and installed via **Reinstall** over the existing Barn plugin (slot 2), preserving Google authorization, rule configuration and persistent cache. An HTTP 504 appeared during installation, but the plugin subsequently started as `0.4.12`, refreshed Google successfully, achieved a trusted cache, verified type-2 variable writes/readback, and showed the IoX node **Connected**. Tested invalid `+120` start offset: Google refresh succeeded, local evaluation correctly rejected the invalid interval, and no state decisions were produced; restoring `-120` recovered trusted scheduling and a verified desired-ON result. A new eisy-ui system backup succeeded afterward. Issues #4 and #5 closed following live acceptance. This is **Beta acceptance**, not proof of a full ON→OFF lifecycle, restore test, token longevity, or resolution of the HTTP 504 installer warning.

## 0.4.11 — Intermediate maintenance build (installed on Barn before 0.4.12)

- Point plugin documentation to the public CalendarRules website.
- Point the license link to the public MIT license.
- Align the plugin metadata and eisy-ui reported runtime version at `0.4.11`.
- Add release-contract checks and an isolated upgrade acceptance plan.

No changes to calendar matching, event offsets, polling, Google OAuth, cache, IoX target validation, write gating, reconciliation, installation dependencies, or the publisher identifier.

**Historical status:** This build was observed running on the Barn before the successful 0.4.12 Beta upgrade. The native **Reinstall** action was used for 0.4.12; no separate **Update Now** control was observed.

## 0.4.10 — Native Beta baseline

Installed from the eisy-ui Beta Plugin Store on a separate eisy/ISY Portal account. Calendar retrieval, OAuth authorization, rule matching, trusted scheduling, and a real IoX type-2 state-variable write/readback were demonstrated. The full scheduled event lifecycle, store upgrade/restore, and long-lived OAuth token behavior require further acceptance testing.
