# CalendarRules

Google Calendar rule automation for Universal Devices eisy / IoX.

> **Commercially available — v0.4.14.** CalendarRules is available from the Universal Devices eisy-ui Plugin Store in two Standard options: a free 30-day trial or a $20 perpetual license. The perpetual license is a one-time purchase; no subscription is required. Both options use CalendarRules v0.4.14. Open the Plugin Store on your eisy to install CalendarRules. Commercial availability does not mean that all operational validation is complete; start with a dedicated, unused state variable and review the safety guidance before connecting equipment.

> **Maintenance candidate — v0.4.16.** The source tree contains an unreleased remediation for eisy-ui's platform-managed persistent-cache permissions and for separately reporting Google synchronization, trusted memory and durable cache health. Production store settings remain unchanged pending review, isolated acceptance and proof of backup inclusion.

CalendarRules reads selected Google Calendars, matches event **titles or locations**, applies timing offsets, and computes 0/1 values for **existing IoX type-2 state variables**. The ISY owner's programs decide how those variables affect HVAC, lighting, access control, notifications, or other devices.

## Documentation and help

| Goal | Guide |
| --- | --- |
| Install and test safely | [Getting started](docs/getting-started.md) |
| Understand configuration and offsets | [Configuration reference](docs/configuration-reference.md) |
| Diagnose warnings and installation/backup problems | [Troubleshooting](docs/troubleshooting.md) |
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

Historical Beta validation established important behavior without completing every lifecycle and recovery test. On November 15, 2026, v0.4.14 was installed on the Barn eisy; trusted calendar evaluation, an open write gate, and an IoX state write/readback were observed, but the available evidence did not establish first-poll timing. The earlier v0.4.12 test used the existing plugin's **Reinstall** control and retained authorization, saved rules, trusted schedule cache and IoX variable targets 32/33. The IoX node reported **Connected**, actual polling opened the write gate, and type-2 write/readback was verified.

An intentionally invalid start offset (`+120` against a shorter event) produced a specific local-interval warning while accurately reporting that Google refresh succeeded. No state decisions were made until the offset was restored to `-120`, after which trusted evaluation and verified reconciliation resumed. The owner confirmed an eisy-ui system backup succeeded after the update. See [changelog](CHANGELOG.md).

**Still pending:** a complete ON→OFF lifecycle acceptance, full restore and failed-update recovery, long-lived OAuth token behavior and public Google OAuth review. The installer displayed an HTTP 504 timeout warning during an earlier upgrade even though installation subsequently completed; the cause remains unresolved. Backup completion does not prove that the private CalendarRules cache was included; [issue #17](https://github.com/mike-2545/CalendarRules/issues/17) remains open. See the [changelog](CHANGELOG.md) for the preserved version-by-version Beta acceptance record.

## License

MIT. Distribution terms in the eisy-ui store are separate from the source license.
