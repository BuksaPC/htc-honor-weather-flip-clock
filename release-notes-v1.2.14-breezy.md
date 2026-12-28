## HTC Weather Clock Breezy edition v1.2.14 (Dec 2026)

Fixes for problems reported on Reddit and found in a code audit, and three new settings.

### Fixed

- **"Add a location in Breezy Weather" showed although a city was set.** When Breezy didn't answer in time, the widget took that for "no locations". It now keeps the weather it has and asks again, and only shows the message once Breezy has really said so twice.
- **"Problem loading widget" on Android 11 and older.** The clock's updates used view actions that launchers only accept since Android 12.
- **The old time showed after unlocking.** The clock now gets the right time while the lock screen is still up, and the unlock flip starts from that. The Sense way (flip from an hour earlier) is a setting now, see below.
- **The clock could stay a minute behind** when the minute changed during the unlock flip.
- **The 5-day forecast was cut off** on a widget three rows high on home screens with low rows (a 5x6 grid). The widget now scales down a little so that all of it fits (Android 12+).
- **Weather updates no longer cut a running flip short.**
- **After changing the city in Breezy,** the old city's weather could stay on the widget as the new one's if Breezy didn't answer at that moment.

### Added

- **Show the hour with two digits** (07:30), in both clock designs.
- **Widget background:** normal, lighter, faint or none (transparent).
- **Flip from an earlier time, as Sense did:** the unlock effect of earlier versions. On by default on Honor phones, off on others, where the earlier time could show for too long.

### Known issue

- On Android 11 and older, AM/PM overlaps the leading zero of a two-digit hour.

### Tested

On Android 11 and Android 17 emulators, with a stand-in for Breezy Weather that can be made to fail. Not yet on a real phone: if something looks wrong, **Unlock & battery check → Copy report** in the widget settings helps.

### Install

Download **`HTC-WeatherClock-10.10.1059527-android36-v1.2.14-breezy.apk`** below and install it over v1.2.13-breezy or any earlier Breezy edition. Your widgets and settings stay. First time? See the [README](README.md#install).

### Package info

- **Package:** `com.htc.widget.weatherclock`
- **versionCode:** `663091323`
- **versionName:** `10.10.1059527-android36-v1.2.14-breezy`
- **minSdk** 24 (Android 7.0) · **targetSdk** 36
- **SHA-256:** `c4f80845a9176618f5c2c2c67d78d96286b820a90d6e2deeb26d44a26e760744`
