# Implementation and interoperability status

This table separates source support from a fresh end-to-end result. “Unverified” means there is no
current, reproducible runtime evidence for the full proposal on that platform.

| User agent / platform | API source | Permission UI | Native SSM | AMT | Fresh end-to-end playback |
| --- | --- | --- | --- | --- | --- |
| Chromium desktop Linux | partial | unverified | unit-tested | IPv4/IPv6 code and unit-tested | unverified |
| Chromium desktop macOS | partial | unverified | unit-tested | code present | unverified |
| Chromium desktop Windows | partial | unverified | source/unit coverage | code present | unverified |
| Chromium Android | partial | source and APK evidence | device evidence exists for an older artifact | device AMT evidence exists, latest parity unverified | unverified for current source |
| Chromium iOS | permission bridge and full-app work in progress | simulator launch only | entitlement-dependent | source path present | unverified |
| Firefox desktop | source queue contains API and diagnostics | source coverage | source queue contains native backend | source queue contains IPv4/IPv6 AMT | unverified for latest queue |
| Firefox Android/iOS | portable backend source checks | UI integration requires full browser builds | entitlement/platform dependent | source checks pass | unverified |
| WebKit | no implementation | n/a | n/a | n/a | unverified |

This is intentionally conservative. A platform becomes verified only after a fresh build from a
known revision, a trusted user action, permission persistence/revocation checks, native and tunnel
path diagnostics, authenticated datagram counts, and decoded application output are captured.
