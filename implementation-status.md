# Implementation and interoperability status

This table separates source support from a fresh end-to-end result. “Unverified” means there is no
current, reproducible runtime evidence for the full proposal on that platform.

| User agent / platform | API source | Permission UI | Native SSM | AMT | Fresh end-to-end playback |
| --- | --- | --- | --- | --- | --- |
| Chromium desktop Linux | partial | unverified | unit-tested | Four inner/outer AMT families covered by source/tests; runtime unverified | unverified |
| Chromium desktop macOS | partial | unverified | unit-tested | Four inner/outer AMT families covered by source/tests; runtime unverified | unverified |
| Chromium desktop Windows | partial | unverified | source/unit coverage | Four inner/outer AMT families covered by source/tests; runtime unverified | unverified |
| Chromium Android | partial | source and APK evidence | device evidence exists for an older artifact | device AMT evidence exists, latest parity unverified | unverified for current source |
| Chromium iOS | permission bridge and full-app work in progress | simulator launch only | entitlement-dependent | source path present | unverified |
| Firefox desktop | source queue contains API and diagnostics | source coverage | source queue contains native backend | current queue is IPv4-inner; IPv6 AMT remains unverified | unverified for latest queue |
| Firefox Android/iOS | portable backend source checks | UI integration requires full browser builds | entitlement/platform dependent | current queue is IPv4-inner; IPv6 AMT remains unverified | unverified |
| WebKit | no implementation | n/a | n/a | n/a | unverified |

This is intentionally conservative. A platform becomes verified only after a fresh build from a
known revision, a trusted user action, permission persistence/revocation checks, native and tunnel
path diagnostics, authenticated datagram counts, and decoded application output are captured.

The specification requires a user agent to support each inner/outer AMT family combination that it
advertises and to reject unsupported combinations consistently. Chromium source/tests now cover the
four-way matrix, but no current browser/device playback receipt proves it. Firefox source/runtime
evidence remains incomplete for the four-way matrix, so its cells remain explicitly open.
