# CalendarRules

Google Calendar rule automation for Universal Devices eisy / IoX.

> **Commercially available — v0.4.17.** CalendarRules is available from the Universal Devices eisy-ui Plugin Store in two Standard options: a free 30-day trial or a $20 perpetual license. The perpetual license is a one-time purchase; no subscription is required. Both options install v0.4.17 under the existing CalendarRules plugin identity. Start with a dedicated, unused state variable and review the safety guidance before connecting equipment.

Version 0.4.17 corrects fresh-install persistence: when the native platform has not yet created CalendarRules' immediate `persist` child, the plugin can provision it securely, verify inherited platform ownership and access controls, and save the trusted schedule cache. It preserves strict path, type, symlink, mode, native ACL, checksum and atomic-replacement validation; a failed persistence check still fails closed for durable storage while current trusted scheduling health is reported separately.

CalendarRules reads selected Google Calendars, matches event **titles or locations**, applies timing offsets, and computes 0/1 values for **existing IoX type-2 state variables**. The ISY owner's programs decide how those variables affect HVAC, lighting, access control, notifications, or other devices.

## Documentation and help

| Goal | Guide |
| --- | --- |
| Install and test safely | [Getting started](docs/getting-started.md) |
| Understand configuration and offsets | [Configuration reference](docs/configuration-reference.md) |
| Diagnose warnings and installation/backup problems | [Troubleshooting](docs/troubleshooting.md) |
| Review the current commercial release | [v0.4.17 release notes](docs/release-0.4.17-notes.md) |
| Build ISY programs from schedule signals | [ISY program examples](docs/isy-program-examples.md) |
| Privacy and security | [Security](SECURITY.md) · [Privacy](https://calendarrules.org/privacy/) |
| Report an issue | [GitHub Issues](https://github.com/mike-2545/CalendarRules/issues) |

**Website:** https://calendarrules.org

## Safety principles

- Google OAuth uses read-only Calendar scopes.
- CalendarRules never creates a state variable. Owners supply existing type-2 IDs.
- A stale or untrusted schedule must not be mistaken for an empty calendar.
- If the plugin stops, loses authorization, the trial expires, or its license becomes unavailable, the last IoX variable value may remain unchanged, including **1**. Build independent fail-safe programs for equipment.
- Use isolated test variables before connecting the plugin to real automations.

## Operational validation and known limitations

Native FreeBSD acceptance verified fresh persistent-directory provisioning, inherited ownership/group, group-private modes, native ACLs, cache integrity, all 37 installed package entries, same-slot reinstall, scheduled ON/OFF behavior, rollback compatibility and exact CalendarRules cache inclusion in an eisy-ui backup. Google synchronization, trusted in-memory scheduling and persistent-cache health are reported independently. See the [changelog](CHANGELOG.md) and [v0.4.17 acceptance record](docs/release-0.4.17-acceptance.md).

A normal customer-facing update from v0.4.16 Standard Perpetual to v0.4.17 also passed with configuration, authorization, license and verified persistence retained. eisy-ui displayed an HTTP 504 while the update nevertheless completed; its cause remains unconfirmed. Check installed status before retrying an update after such a warning.

**Still pending:** forced-offline restart recovery on native hardware, a complete system-backup restore exercise, long-lived OAuth token behavior and public Google OAuth review. Earlier installer and platform history remains preserved in the changelog. Operators should still inspect backup skipped-file reporting and verify important plugin data rather than treating backup completion alone as proof of inclusion.

## License

MIT. Distribution terms in the eisy-ui store are separate from the source license.
