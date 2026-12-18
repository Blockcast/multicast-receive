# Implementation and interoperability status

This table separates source support from a fresh end-to-end result. “Unverified” means there is no
current, reproducible runtime evidence for the full proposal on that platform.

| User agent / platform | API source | Permission UI | Native SSM | AMT | Fresh end-to-end playback |
| --- | --- | --- | --- | --- | --- |
| Chromium desktop Linux | partial | unverified | unit-tested | IPv4-inner AMT; IPv6-inner AMT not verified | unverified |
| Chromium desktop macOS | partial | unverified | unit-tested | IPv4-inner AMT; IPv6-inner AMT not verified | unverified |
| Chromium desktop Windows | partial | unverified | source/unit coverage | IPv4-inner AMT; IPv6-inner AMT not verified | unverified |
| Chromium Android | partial | source and APK evidence | device evidence exists for an older artifact | device AMT evidence exists, latest parity unverified | unverified for current source |
| Chromium iOS | permission bridge and full-app work in progress | simulator launch only | entitlement-dependent | source path present | unverified |
| Firefox desktop | source queue contains API and diagnostics | source coverage | source queue contains native backend | current queue is IPv4-inner; IPv6 AMT remains unverified | unverified for latest queue |
| Firefox Android | portable backend source checks | UI integration requires full browser builds | platform dependent | current queue is IPv4-inner; IPv6 AMT remains unverified | unverified |
| Firefox iOS | explicitly unsupported (see [below](#firefox-on-ios)) | n/a | n/a | n/a | n/a |
| WebKit | no implementation | n/a | n/a | n/a | unverified |

This is intentionally conservative. A platform becomes verified only after a fresh build from a
known revision, a trusted user action, permission persistence/revocation checks, native and tunnel
path diagnostics, authenticated datagram counts, and decoded application output are captured.

The specification requires a user agent to support each inner/outer AMT family combination that it
advertises and to reject unsupported combinations consistently. The current Chromium and Firefox
work is not yet evidence of that full four-way AMT matrix, so those cells remain explicitly open.

### Firefox on iOS

Firefox for iOS renders with the system WebKit engine, not Gecko: App Store Review Guideline 2.5.6
requires web browsers to use WebKit, except where Apple grants a browser-engine entitlement
(BrowserEngineKit), which is limited to some regions. The Gecko implementation therefore cannot run
in Firefox on iOS. That cell is explicitly unsupported, not untested. On iOS, the API's availability
follows the WebKit row.
