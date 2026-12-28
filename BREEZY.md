# HTC Weather Clock: Breezy Weather edition

A version of the mod (based on HTC's v1.2.4 build) that gets all of its weather from **[Breezy Weather](https://github.com/breezy-weather/breezy-weather)**. Breezy is a free, open-source weather app with 50+ weather sources, and it shares its data with apps you allow. The widget's own Open-Meteo, GPS and geocoding code is gone, and so is the Honor bridge.

It works on any phone with **Android 7.0 or newer**.

| | |
|---|---|
| **Output** | `HTC-WeatherClock-v1.2.15-breezy.apk` (version `10.10.1059527-android36-v1.2.15-breezy`) |
| **Needs** | Breezy Weather 6.x ([F-Droid](https://f-droid.org/packages/org.breezyweather/) or [GitHub](https://github.com/breezy-weather/breezy-weather/releases)) |
| **Root / adb** | Not needed |
| **Network** | The widget has **no internet permission**. Breezy does the fetching |

## Setup

1. Install Breezy Weather and add your location, or allow its current location.
2. Add the widget. Until it can read Breezy, the info bar shows what's missing: **Tap to install Breezy Weather**, **Tap to allow Breezy Weather**, or **Add a location in Breezy Weather**. Tapping it opens the setup screen, which links to F-Droid or GitHub or asks for the permission.
3. Optional, but recommended: in Breezy, go to **Settings → External modules → Data sharing → Send Breezy Weather Location Update Notifier data** and switch on **Weather Clock Widget**. The widget then updates the moment Breezy refreshes, instead of on its next check.

To change how often the weather refreshes, set **Breezy → Settings → Background updates**. The widget follows Breezy.

## What you get

- Breezy's current temperature, condition, feels-like temperature, humidity, wind and visibility.
- A 7-day forecast with day and night conditions, and a 12-hour forecast.
- Sunrise and sunset, calculated on the device from the location (Breezy doesn't share them). They decide day or night for the icon and the animation everywhere in the widget.
- **Tap the weather icon:** the Sense 3 animation for the condition the widget shows. Tap again to open Breezy. A setting can make the icon open Breezy directly instead. Day or night is checked again at the moment you tap, so a widget drawn before sunset still gets the night scene after it.
- **Tap the temperature:** opens Breezy, with no animation.
- **Tap the city name:** opens the widget's own settings (see below). The same screen appears when you add the widget.
- **High/low:** today's daytime high, and the low of the night you're in (before sunrise, last night; after it, tonight). That's the same pair Breezy shows in its header ("Night: 7° • Day: 15°").
- **Changing location in Breezy:** the widget shows Breezy's current-position location, or else its first location. With data sharing on, Breezy notifies the widget when you add, reorder or remove locations, so it switches within seconds. Without it, the widget catches up within 10 minutes while the screen is on.

## Settings

These replace HTC's "Select a city" for the weather widgets. The dual, travel and digital clocks keep HTC's picker, because there it chooses a time zone.

- **Weather source:** Breezy status (city, temperature, high/low, last update), plus buttons to open Breezy and Breezy's settings. Shows **Set up** while Breezy is missing, not allowed, or has no location.
- **Clock design:** HTC's later look, or the classic flip clock of the HTC Hero and Desire.
- **Temperature:** °C or °F, and **Show the feels-like temperature**. When it's on, the widget shows a small "Feels like" label before the number.
- **After unlocking:** nothing, the flip, the weather animation over the home screen (`UnlockWeather`: an overlay window, played only when usage access shows the launcher in front), or both. **Flip sound** with the unlock flip.
- **Weather on the widget:** **Animate weather changes** (`WeatherChange`), **Animated weather icon (as on HTC HD2)** (`IconFx`: off, HD2 style after unlocking, HD2 original, or always), **Weather icon size** and **Forecast icon size** (`WidgetLook`, Android 12+), **Show weather alerts in place of the date**, **Tapping the date opens the calendar**, **Weather in notifications** (`WeatherNotification`).
- **Tapping the weather:** play the Sense animation, play it then show the forecast panel (`ForecastPanel`), or open Breezy.
- **Tapping the clock:** open the alarm clock, or flip the clock to the same time, as on Sense (`ClockTap`).
- **Weather animation:** the Sense 3 scene or HTC Weather's full-screen video; for the Sense 3 scene, **Animation size** (grows out of the icon, or full screen as on HD2) and **Hide the widget's weather icon while the animation plays**. **Animation sound** on or off (it only plays when the ringer is on).
- **Troubleshooting:** a warning when Android restricts the widget in the background, **Unlock & battery check** (`DiagnosticsActivity`) and **Debug log**.
- **Updates:** where to set Breezy's refresh rate and how to turn on instant updates.

When you add a widget, it's set to the Breezy location and added straight away, so pressing Back on the settings screen doesn't cancel it.

## How it works

| Piece | Role |
|---|---|
| `BreezyWeather.java` | Reads `content://org.breezyweather.provider.weather` (permission `org.breezyweather.READ_PROVIDER`, granted by the user): locations, then the gzipped JSON weather in °C, mph and miles. Builds the HTC data rows, maps Breezy's codes (`clear`, `partly_cloudy`, `rain`…) to AccuWeather codes, calculates sunrise and sunset (NOAA), and draws the setup hint |
| `OpenMeteoBridge.java` | Replaces the 22,000-line smali bridge. It's the same provider (same authorities, same SharedPreferences tables, so existing widgets keep their cities and settings), but every weather row comes from Breezy. It syncs in the background: on Breezy's broadcast, every 10 minutes while the screen is on (the existing clock tick), and when a city is added |
| `BreezyUpdateReceiver.java` | Receives Breezy's `org.breezyweather.ACTION_UPDATE_NOTIFIER` and re-reads Breezy |
| `ClockSetupActivity.java` | The setup flow: install Breezy, allow access, add a location. Then the optional calendar and notification access, and exact alarms for the flip clock |
| `WeatherSettingsActivity.java` | The settings screen above. `HtcClockSetting.onCreate` hands weather widgets (types 5–9) to it with `FLAG_ACTIVITY_FORWARD_RESULT`, so it also acts as their configure activity. It sets the widget to "current location" through `WidgetUtils.updateWidgetOptions` |
| `WeatherAnim.java` | The tap gets its condition from the widget's own icon (`CityInfo.getConditionId()` / `isDay()`), so the animation always matches. A tap during the animation opens Breezy. Placement: see below |
| `source/tools/breezy_manifest.py` + `source/tools/axml.py` | A small binary-manifest (AXML) editor. Removes `INTERNET`, the three location permissions and the GPS receiver. Adds the Breezy permission and update receiver. Points `<queries>` at `org.breezyweather` |

**Smali changes:**
- **Removed:** `OpenMeteoBridge*`, `WeatherMotion*`, `PhoneWeather`, `ClockSetupActivity*`, `AccuWeatherLinks` (about 24,000 lines). The new Java code is about 1,300 lines.
- **`AccuWeatherOnlineSearchHelper.textSearching`:** now calls `BreezyWeather.searchCities`.
- **`AddCity.isNetworkAvailable`:** always true, because the search is local.
- **`WeatherBase`:** the weather tap passes the condition; the city name opens the widget settings again; "location off" opens the Breezy setup.
- **v1.2.7, flip clock:**
  - **`FlipClockTicker`:** the minute alarm is always armed. It no longer cancels on `SCREEN_OFF` or when not interactive. Each broadcast first calls `ClockLog.tick` and `FlipAnimV3.onAction`.
  - **`FlipAnim.play` / `isPlaying`:** go to `FlipAnimV3`.
  - **`FlipAnimV1` / `FlipAnimV2` `pushFrame`:** the base shows the new digits under the falling flap. They're unused now.
  - **`FlipStyle.smali`:** removed. It's in Java now, and always V3.
  - **`FlipTickJob.onStartJob`:** logs.
- **v1.2.8:**
  - **`FlipClockTicker.armHandler` / `FlipClockTicker$1.run`:** the handler pulse (once a second, every 50 ms near each minute) only runs while a catch-up is pending. The exact minute alarm keeps the time.
  - **`FlipClockTicker.schedule`:** no longer enqueues `FlipTickJob` (it was a fourth minute tick).
  - **Manifest:** `FlipClockTicker`, `FlipStyleActivity` and `ClockPulseActivity` aren't exported. `allowBackup` is off. The unused `ClockTickService` and the permissions only it needed (foreground service, notifications, battery-optimisation request, wake lock) are gone. New: `ScreenWatch` receiver, `SYSTEM_ALERT_WINDOW`, `PACKAGE_USAGE_STATS`, and a `<queries>` entry for launchers.
- **`WeatherBar.apply`:** draws the setup hint.
- **`WeatherBase.setWeatherClick`:** also calls `WeatherAnim.setTemperatureClick`, so the temperature views open Breezy.
- **`HtcClockSetting.onCreate`:** hands weather widgets to `WeatherSettingsActivity`. The manifest declares the new activity.
- **`FlipClockTicker`:** no GPS motion watcher.
- **`CityInfo.isDay`:** returns `BreezyWeather.isDay(htcValue)`: day or night from our sunrise/sunset at the Breezy location (kept in prefs as `sun_place`). HTC's own check parses sunrise/sunset strings in the city's time zone and isn't used any more.

### Current condition

Breezy's current weather code is used when it's a known code and Breezy's data is less than an hour old. Otherwise the widget uses Breezy's forecast for the current hour, then today's day or night half. Some sources give no current condition. Before v1.2.5 the widget fell back to "clear" then, which showed sunshine (icon and animation) while it rained. The sync log shows Breezy's raw code, e.g. `code 7 (Breezy cloudy day)`.

### Sunrise and sunset (fixed in v1.2.5)

`Sun.at` is the NOAA/Wikipedia sunrise equation. Its day number must be a whole day: the local date at 12:00 UTC. v1.2.4 used the instant of local noon instead, which moved sunrise and sunset by the UTC offset. Near UTC+1 that's about an hour; in India (UTC+5:30) sunset came out at 12:13, so the widget showed night icons and night animations from noon. Checked against real times for Delhi, New York, Sydney, Tokyo, Kiribati (UTC+14) and Tromsø.

### Sunrise and sunset strings (fixed in v1.2.6)

HTC's library doesn't take the current condition code as is. `WeatherData.getCurrentDataStatus` works out day or night itself, from the current time in the city's time zone and today's `fstSunrise`/`fstSunset`, and converts the code to its day or night version (`convertConditionID`). It only reads times like `7:25 AM`. Up to v1.2.5 the widget wrote `725`, which it couldn't parse, so it used 6:00 AM–6:00 PM. Between 6 AM and sunrise, and between sunset and 6 PM, the widget then showed the wrong icon and text, e.g. "Sunny" at 6:35 AM before dawn, while the tap (which uses the widget's own sunrise) played the night scene.

The times are now written as `h:mm AM/PM` in `Locale.US`, whatever the phone's language or 12/24-hour setting; they are never shown. The 12 o'clock hours are written as 0 (`0:40 PM`), because `convertHourMinute` adds 12 to every PM hour.

### Animation placement

The Sense 3 scenes (588×818) were made for a phone-width screen with the clock at the top; the widget's weather icon sits at about 50% / 47% of the scene.

- **Size:** the scene is scaled to `min(screen width, 0.62 × screen height)`, so on tablets and unfolded foldables it stays phone-sized instead of stretching to the full width. On phones that's the full width, as before.
- **Position:** when the launcher reports where the tap was (`Intent.getSourceBounds()`, which Launcher3-based launchers provide), the scene's icon point is moved onto the tapped icon, so it follows the widget anywhere on the screen. Honor's launcher doesn't report it; then the scene starts at the top of the screen, centred.

### Battery

Measured on an Honor MBH-N49 (Android 16) over 25 h on battery, including a lot of test taps:

| | |
|---|---|
| Estimated use | about 4 mAh (≈ 0.07% of a 5,820 mAh battery), 0.76 mAh of it in the foreground (animations, settings) |
| CPU time | 11.6 s |
| Wakelocks | 0.24 s |
| Wake-up alarms | 0. The minute tick and weather refresh are non-waking `RTC` alarms, skipped while the phone sleeps |
| GPS / network | none |
| Cold start | 24–75 ms |

Each minute tick costs about 25 ms of CPU while the screen is on.

### Flip clock (v1.2.7)

**HTC's original.** The Sense 3 clock widget (`HtcClock3DWidget`) drew the flip in 3D: `DigitControl` and `HtcDigitalClock42View` in its code, the `tile_flip_anim` timeline in `Clock_weather_4x2.m10`.
- **The flap** turns 0–180° about the hinge over 10 frames at 29.97 fps, eased: 0, 5, 19, 39, 63, 90, 117, 141, 161, 175, 180°. The old top half is its front (frames 0–5) and the new bottom half its back (frames 5–10).
- **Speed:** a time change plays at speed 0.5 (0.67 s). On unlock (`prepareAnimation` at the lock screen, `startAnimation` when the home screen is back) the cards are set an hour and two minutes back, then the hour flips once at speed 0.5 and the minute twice at speed 1.0 (0.33 s each).

**The flaps are played by the launcher.** A widget can't animate itself. The earlier modder's V1/V2 pushed a new frame dozens of times per flip, and stuttered whenever the process was frozen. Instead:
- **The layouts.** `source/flipdown/build_layouts.py` rebuilds the 4x2 hour and minute card layouts. Each card gets flap copies of itself: the card face from `specific_weather_clock_4x2_digital_tab`, plus the card's digit row aligned to the card, so the flap digits sit exactly on the real ones.
  - T: the old top half, which folds onto the hinge.
  - B: the old bottom half, static.
  - N: the new bottom half, which drops from the hinge.
  - T2/N2 and T3/N3: the same at double speed, the second pair delayed, for the unlock's two quick minute flips.
- **The animations.** Each flap is a single-child `ViewFlipper`, and `setDisplayedChild(0)` restarts its in-animation.
  - The fold's height follows t⁴ and the drop's 1−(1−t)³. Those curves match the flap's projected height through the scene's camera frame by frame. A 5% widening averages the perspective.
  - The anims overwrite unused anim resources (`flip_in`, `flip_out`, `leftmost`, `rightmost`, `mf_window_no`, `common_gallery_filmstrip_entry`, `slide_in_right2`, `slide_in_up`). The extra views use ids that no widget layout uses.
- **The half digits.** `clock_weather_N_top`/`_bot` are rewritten as full-size digits with the other half transparent, cut at the hinge.
- **The build step.** The script dumps the compiled layouts with `aapt2 dump xmltree`, turns them back into source XML and compiles them with `aapt2 link --stable-ids` (pinned to the APK's resource IDs) and `--min-sdk-version 24`. Without that option, aapt2 moves every attribute into a `layout-v1` copy.
- **`FlipAnimV3.java`:** one partial update per flip. It sets the base digits, then fills, shows and restarts the flaps. A second update hides them afterwards.

**The host replays the merged actions.** The launcher re-applies every merged partial action on each later update. A replayed `setDisplayedChild` would restart the flip, so flaps are only visible during a flip, and a whole unlock sequence goes out as one update.

**Minute ticks.**
- **Exact alarms without asking.** The manifest declares `USE_EXACT_ALARM`, which is granted at install. Without exact alarms, Android delivered the minute alarm up to about 45 s late. Together with Honor freezing the process, that was the clock lag.
- **Always armed.** The non-wakeup minute alarm is now armed even when the screen is off, so it fires the moment the screen comes back.

**Unlock on Honor.**
- **The problem:** Honor holds `USER_PRESENT` and `SCREEN_OFF` back from a cached process, and manifest receivers don't get them at all. On face unlock, Honor also sends `USER_PRESENT` while the lock screen is still up.
- **`UnlockWatchJob`:** started on screen-on, it keeps the process un-cached while the screen is on.
  - While the lock screen is up it polls the keyguard (100 ms). After that it only waits for `SCREEN_OFF`.
  - On screen-off it waits for the panel to go off, so the change doesn't show during the fade, and sets the cards back.
  - The first run is an expedited job. Renewals are regular jobs.
- **The launcher applies updates late.** Honor's launcher applies widget updates only about a second after it shows again. The unlock flip therefore starts about a second after the home screen appears, and the set-back must already be in place when the launcher stops drawing.
- **Turning it off:** the widget settings have "Flip the clock when unlocking" (`flip_clock_setup` / `unlock_flip`).

### Unlock watch (v1.2.8)

Android 14+ holds `SCREEN_ON`/`SCREEN_OFF` back from a frozen (cached) app, and Honor and Samsung freeze widget apps soon after the screen goes off, so the unlock flip used to depend on luck. Now:

- **`ScreenWatch`:** at screen-off a non-wakeup exact alarm is set for a second later. It never wakes the phone; Android delivers it as soon as the phone wakes (at the latest when the screen comes on), and alarms reach frozen apps. Fired with the screen still off (a background wake-up), it's set again 5 s later; once the phone has stayed awake with the screen off for a minute (music, navigation), every 20 s instead. With the screen on it polls the lock screen for up to 8 s.
- **`FlipAnimV3.onAction`** compares the screen with what it last handled on every broadcast and catches up on a missed change.
- **The set-back is kept in prefs** (`flip_clock_setup/prepared`, with the digits in `prepared_h`/`prepared_m`), so a process killed while the screen is off still flips on unlock. Without a set-back there's no unlock flip (it would jump back and forth).
- **The unlock flip starts from the set-back digits** the launcher still shows, not from "now minus 1 h 2 min": after a fingerprint unlock or a while on the lock screen those differ, and the cards used to jump before flipping. The clock log shows `UNLOCK_FLIP from 8:26 via 28 to 9:29`.
- **Only when needed:** nothing watches the unlock unless the unlock weather animation is on, or the unlock flip is on and a clock widget is on the home screen.
- **`UnlockWatchJob`** still keeps the process awake while the screen is on, so `SCREEN_OFF` arrives. It does no work after the unlock, and the ticker's once-a-second pulse no longer runs, so this costs memory rather than CPU. A running job holds a wakelock; if `SCREEN_OFF` were lost the phone would stay awake until the run ends (up to 8 min), so the job also checks the screen every 10 s and ends itself (`WATCH no SCREEN_OFF` in the clock log).

### Weather changes, alerts, forecast (v1.2.8)

- **`build_weather_change.py`** wraps the 4x2 icon (`sun`) and temperature in a FrameLayout with a hidden overlay copy (ViewFlipper + ImageView/TextView, spare appcompat ids `action_bar_spinner`/`action_menu_divider` and `action_menu_presenter`/`split_action_bar`, anim `abc_slide_out_top` = fade out with a slight zoom). `WeatherChange` (called from `WeatherBar.apply` via `BreezyWeather.setupHint`) shows the overlay with the old value when the stored weather changes, and hides it again after the fade, the same pattern as the flip flaps.
- **Alerts:** the Breezy query asks for alerts; the row keeps those in force (`alerts`: headline, severity, end).
- **Forecast panel:** built from the stored rows' `;`-separated hourly and daily lists, with HTC's colour icons (`LocalStateResources.getConditionResourceId_Color`) and condition names (`WeatherText.getConditionText`).
- **Notification card (`NotificationCard`):** the weather notification is a picture card: HTC Weather's backdrop for the condition (the landscape set, copied to `assets/notif_bg` by `build_notification.py`, not kept in the repo) behind the icon, temperature, condition or alert and place, and, expanded, the alert line and the next five days (`WidgetForecast.fill`). The resources are compiled, so the card takes over two layouts nothing uses (`specific_weather_clock_4x2_digital_tab_hour`/`_tab_minute`) and existing ids. The backdrop is cut to a band around its subject, scaled to 720 px and dimmed by its brightness. Android puts its own header around custom views, so it's a card inside the notification, not edge to edge. If anything is missing it falls back to the plain notification.
- **5-day forecast row (`WidgetForecast`):** `build_weather_change.py` also adds a hidden row below `background_panel` in the 4x2 layout (background `common_panel_dark`, HTC's unused ids `forecast_row`/`fc_day_N`/`fc_icon_N`/`fc_temp_N`). The views are top-aligned in a full-height root, so the row only shows when the widget is a row taller and is cut off otherwise. Filled on every redraw from the stored days, starting at tomorrow by each day's date (`fstEpochDate`, new in the row), so it's right after midnight before the next sync. It shows the main place.
- **Weather notification** is only re-posted when what it shows changes, not after every sync.
- **Rain warning (`RainWarning`):** after each sync, the first hour within the next two with a wet condition code (12–26, 29, 39–44) or a ≥ 60% chance, unless it's already wet. One notification per spell (`breezy/rain_wet_at`: no new one until 3 h without rain expected), channel "Rain warnings", gone an hour after the rain was due. Debug builds: `am broadcast -a com.htc.widget.weatherclock.RAIN_TEST -n com.htc.widget.weatherclock/.openmeteo.FlipClockTicker` fakes rain in the next hour.
- **Weather animation timing:** the scene's clock and its sound start on the first frame drawn (the sound is prepared while the scene loads), and the textures are uploaded to the GPU while loading (`prepareToDraw`), so the start is no longer skipped when the window takes a moment to show.
- **Flip click:** `assets/flip_click.wav`, synthesised by `flipdown/make_click.py` (no HTC asset). `wav` is in `apktool.yml`'s `doNotCompress`, so `SoundPool` can open it.

### Unlock watch (v1.2.9)

- **`ScreenWatch` after a background wake** (screen still off) sets its alarm 1 s ahead for the first three in a row, then 5 s and 20 s: a notification's wake is usually over within a second, so the alarm stays pending and is delivered the moment the screen comes on. Before, it was 5 s ahead from the first, and a screen-on in that window was noticed up to 5 s late.
- **The lock screen is watched for as long as it shows** with the screen on: each 8 s run ends by setting the alarm again, so a slow PIN, pattern or face unlock no longer waits for the minute tick when `UnlockWatchJob` hasn't started.

### Clock design (v1.2.9)

- **Setting "Clock design"** (`flip_clock_setup/design_classic`, `FlipStyle.classic`): HTC's later look, or the flip clock of the HTC Hero and Desire (Sense 1.x): its digits, its white cards with the hinge line and the stacked page edges above and below them, its dark glass panel behind the cards and the weather, a larger weather icon lower down, and the 5-day row as on HTC's weather of that time (icon, high/low with the low in grey, day name; "Tomorrow" first) on the same glass.
- **`build_classic.py`** takes the images from `HtcClockWidget.apk` of the Desire HD's first ROM (Android 2.2, 1.32.405.6, on archive.org as `htc-chronologia-6`): `flip_N`, `weather_clock_tab_up`/`_down`, `flip_clock_divider` and `clock_add_weather_base`. The digits are scaled so their hinge matches the current digits'. They go into drawable entries the APK declares but has no files for (`weather_clock_default_N_light`, three `clock_a_half_*`), so `resources.arsc` stays as it is. The design's card layouts go to the four 4x2 `_for_5x5` layouts, which only HTC's launcher used, and the card face to `specific_weather_clock_4x2_forecast`. They're the `build_layouts.py`/`build_weather_change.py` layouts with the Desire's faces and panel; the digits are scaled up a little (`scaleX`/`scaleY`, nothing in the card clips them), and the flaps show the whole digit clipped at the hinge by a half-height frame, as there aren't enough spare drawables for separate halves.
- **Smali:** `WeatherClock4x2ViewSingle.getLayout` returns `FlipStyle.layout4x2(getContext())` (it picked the `_for_5x5` layout when HTC's launcher reported more than four columns); `FlipDigits.apply` and `setAmPm` first map the digit or AM/PM image through `FlipStyle.digit` (the Desire's `flip_am`/`flip_pm` in 12-hour time).
- Debug builds: `am broadcast -a com.htc.widget.weatherclock.RENDER_TEST -n com.htc.widget.weatherclock/.openmeteo.FlipClockTicker` draws the current design to `files/render.png`.

### Sync loop fix (v1.2.10)

- **HTC's sync requests no longer force a sync.** The HTC weather library asks for a sync (`TRIGGER_SYNC_SERVICE`) on every redraw while a row's `lastUpdate` is older than its auto-sync interval. `lastUpdate` is Breezy's refresh time, so when Breezy stopped refreshing (Xiaomi, Honor and others stop it in the background), sync → redraw → request → sync looped several times a second. The broadcasts piled up until the clock stalled and the launcher showed "Fix". `SyncReceiver` and `call()` now treat these requests like any other non-forced sync (at most one a minute); boot, time zone and location changes still force one, and Breezy pushes its own updates.

### Weather video (v1.2.10)

- **Setting "Weather animation"** (`BreezyWeather.animationVideo`): the Sense 3 scene, or HTC Weather's full-screen video for the conditions, as HD2's launcher plays it. It's used both for a weather tap and after unlocking. `WeatherAnim.VideoPlayer` is a TextureView with a muted, looping MediaPlayer, cropped to fill the screen (centred across, anchored at 35% of the height so the sun and moon stay), faded in on its first frame (no black flash), shown 5 s and faded out with the sound. A tap ends it, as with the Sense 3 scene.
- **`build_videos.py`** re-encodes HTC Weather's 1080x1920 backdrop recordings (8 s seamless loops) to 720x1280 H.264 into `assets/weather_video/`, named as `NotificationCard.backdrop` names the scenes (12 MB for all 18), and adds `mp4` to `apktool.yml`'s `doNotCompress`, as `openFd` needs stored entries.

### Animated weather icon (v1.2.10)

- **`IconFx`**, modes in `breezy/icon_fx_mode`, applied on every redraw from `setupHint`:
  - **HD2 style (after unlocking):** the icon grows in with the unlock flip (one push, so the launcher doesn't replay the flip), rain, snow, the sun's rays or lightning play over a "clean" copy of the icon without its own drops, flakes or bolt, then it fades into the static icon. The effects are HTC's Sense 3 textures laid out per icon (`IconFxTable`, generated). The sun or moon is drawn behind the clouds: `AnimScene` now sorts sprites far to near by depth every frame, the layer only breaking ties (HTC's scenes are 3D).
  - **HD2 original:** HD2 launcher's own weather icon animation, played once by a ProgressBar whose indeterminate drawable is an animated WebP (`AnimatedImageDrawable`), then the static icon. It's added to the flip's own settle push, with no redraw of its own.
  - **Always:** the effects loop without stopping (more battery).
  - Unlock race (fixed in v1.2.11): USER_PRESENT and the screen watch both call `FlipAnimV3.unlocked()`. When the second call came before the flip was sent (`introWhenHome` waits about 400 ms for the launcher), it started the icon's own intro, whose partial updates arrived while the flaps were up, so the launcher played the flip again. `sUnlockPending` now skips the icon-only intro while the unlock flip is waiting: the flip's update brings the grow-in. (`sPlaying` can't be used for this: the ticker's catch-up flip also sets it, and the icon would stay hidden.)
  - The icon is hidden when the screen goes off (`IconFx.prepare`), as the clock is, and waits up to 6 s for the unlock intro, so it doesn't show first and then grow in again. The handover back to the static icon is a full redraw (`trigger.weatherwidget`) with the flip's flaps hidden, because launchers re-apply every partial update since the last full one.
- **`flipdown/build_icon_fx.py`** writes the effect textures, the clean icons and the HD2 clips into resource entries nothing in the widget uses (dangling xxxhdpi drawables, HTC's unused `raw/sound_*`, appcompat's `abc_*`), and the layout views (`add_to`, called by `build_weather_change.py` and `build_classic.py`). The icon block and its parents no longer clip their children (`unclip_sun`), so the effects can reach past the icon.
- **`tools/hd2icon/`** renders the HD2 clips: `Hd2Icon.java` runs the HD2 launcher app's own icon renderer headless (`app_process` on an emulator or phone, by reflection) and `render.sh` encodes 2.5 s at 30 fps, 400 px, with the sides faded so the side clouds don't run into the temperature. As on HD2's home screen (0.8), the view has been running a while and the clouds that fly past the camera on first start are left out: the icon fades in at 0.28 of its size and grows to full size in 1.8 s. The HD2 app and its clips aren't in this repo.

### Widget look and taps (v1.2.10)

- **`WidgetLook`:** weather icon size (80–140 %, the `sun_block` resized with negative margins so nothing else moves) and forecast icon size (3 steps). `setViewLayoutWidth`/`Margin` need Android 12.
- **Forecast row:** `build_weather_change.py`'s `fill_below` keeps the 5-day row centred in the space under the clock when the widget is stretched taller, instead of right under the temperature. Its icons are 40 dp (46 dp in the classic design, whose glass strip now follows the row).
- **Tapping the date** opens the calendar only with **Tapping the date opens the calendar** on (on by default); off, the date does nothing. The date and event taps go through `CalendarTapActivity`, whose smali `onCreate` now calls **`CalendarOpen`** (v1.2.12). Until then it tried Outlook first (four ways) whenever Outlook was installed. Now it views the event (`content://com.android.calendar/events/<id>`) or the day (`.../time/<ms>`) with no package, so the default calendar opens. Then it tries the `CATEGORY_APP_CALENDAR` selector, and only then Outlook's launch intent.
- **`ClockTap`:** with "Flip the clock", a tap on the clock flips both cards to the same time (`FlipAnimV3.flipNow`), with the flip click.
- **Tap animation placement:** the Sense 3 scene can play full screen, and the widget's icon can be hidden while it plays, so the animation isn't drawn over the icon.
- **Samsung (One UI):** the 4x2 widget's `minWidth` was HTC's `weather_clock_cell_size_width` (285 dp, 320 dp on wide screens), 5 columns for launchers that size widgets by `minWidth`; One UI's 4-column home screen then left the widget out of its list. `tools/widget_min_width.py` points it at HTC's `cell_size_4` (250 dp).
- **Smali:** `FlipClockTicker` maps the AM/PM image through `FlipStyle.digit` (the minute tick set a different AM/PM image than the redraw, so AM/PM blinked); `WeatherBase.setClockClick` ends with `ClockTap.apply`.

### Startup ANR fix

The widget's provider used to start the flip clock directly in its `onCreate`. The clock code queries the provider itself. Because the provider wasn't published yet, Android created another instance, whose `onCreate` did the same thing, about 110 levels deep. Every cold start took 20–40 s of CPU and ended in a "failed to complete startup" ANR. That showed up as a blank widget after restarts, dead taps and laggy settings.

The clock now starts on the next main-looper turn, after the provider is published. Measured cold start: **0.09 s** (was 23–38 s).

## Building

This repo has the mod's own code in [`source/`](source). The decoded base APK (HTC's code) and the HTC animation assets aren't included.

To build it yourself:

1. **Decode the base APK.** Run `apktool d -r` on `HTC-WeatherClock-10.10.1059527-android36-v1.2.4.apk` into `apktool-project-breezy/`. Apply the smali changes listed above, and copy in the baked `assets/weather_anim/` (see [ANIMATIONS.md](ANIMATIONS.md)).
2. **Get the tools.** Put apktool 2.12.1 (`tools/apktool.jar`) and uber-apk-signer 1.3.0 (`tools/signer.jar`) next to the build script. You also need JDK 11+ and the Android SDK (build-tools 36.0.0, platform `android-36`).
3. **Rebuild the clock card layouts** (needs Pillow):
   ```sh
   python3 source/flipdown/build_layouts.py HTC-WeatherClock-10.10.1059527-android36-v1.2.6-breezy.apk apktool-project-breezy
   ```
   It reads the compiled layouts from a v1.2.6 APK and writes the compiled layouts, anims and half digits into `apktool-project-breezy/res`.
4. **Rebuild the icon and temperature layouts and the click:**
   ```sh
   python3 source/flipdown/build_weather_change.py HTC-WeatherClock-10.10.1059527-android36-v1.2.6-breezy.apk apktool-project-breezy
   python3 source/flipdown/make_click.py apktool-project-breezy
   python3 source/flipdown/build_notification.py HTC-WeatherClock-10.10.1059527-android36-v1.2.6-breezy.apk com.htc.Weather_9.00.914774.apk apktool-project-breezy
   python3 source/flipdown/build_classic.py HTC-WeatherClock-10.10.1059527-android36-v1.2.6-breezy.apk HtcClockWidget.apk apktool-project-breezy
   python3 source/flipdown/build_videos.py ffmpeg htc-weather-videos apktool-project-breezy
   python3 source/flipdown/build_icon_fx.py assets HTC-WeatherClock-10.10.1059527-android36-v1.2.9-breezy.apk apktool-project-breezy <Sense 3 textures> source/breezybridge/src/com/htc/widget/weatherclock/openmeteo
   python3 source/tools/widget_min_width.py apktool-project-breezy
   ```
   `build_notification.py` needs the HTC Weather app's APK (9.00) for its backdrops, and `build_classic.py` the Desire HD's `HtcClockWidget.apk` (from `system.img` of its 1.32.405.6 ROM). `build_videos.py` needs ffmpeg and HTC Weather's backdrop recordings (`weather_<scene>.mp4`). `build_icon_fx.py` needs the Sense 3 textures decoded from `shared.m10` (see [ANIMATIONS.md](ANIMATIONS.md)), OpenCV and the HD2 clips from `tools/hd2icon/render.sh` in `hd2_icon_clips/`.
   The manifest is generated by the build script (`tools/breezy_manifest.py` from the 1.2.4 project's manifest).
5. **Build:**
   ```sh
   ./build-breezy.sh      # → ../HTC-WeatherClock-v1.2.15-breezy.apk (--debug: test hooks kept, *-debug.apk)
   ```
   `breezybridge/src` is compiled into `classes3.dex`. `breezybridge/stubs` are compile-only stand-ins for the smali classes the Java code calls; they aren't dexed. The APK is signed with uber-apk-signer's debug key, the same key as the earlier builds, so it installs over them.

## Troubleshooting

`Android/data/com.htc.widget.weatherclock/files/clock_ticks.txt` logs every flip-clock event: each minute tick, screen on and off, unlock, and the flip. Each line shows what the clock shows and how far behind it is. It's capped at 256 KB. Since v1.2.8 it's only written with **Debug log** on in the widget settings (Troubleshooting).

`Android/data/com.htc.widget.weatherclock/files/breezy_status.txt` logs each sync ("synced 1 rows from Breezy: 8°C, 15°/7° code 35"), startup time, weather taps and errors. Since v1.2.8 it leaves place names out. It's there because some phones (Honor, for example) hide app logs.

### Widget update log and "Add the widget" (v1.2.13; first in the v1.2.12-diag builds)

- Every widget update goes through **`WidgetLog.full/partial`**: the 10 smali call sites (`FlipAnimV1/V2`, `FlipClockTicker`, `RemoteViewData`, `WidgetConfigure$ConfigureTask`) had `invoke-virtual AppWidgetManager->updateAppWidget/partiallyUpdateAppWidget` changed to `invoke-static WidgetLog->full/partial(AppWidgetManager, int, RemoteViews)`, with the same registers; the Java ones call it directly. It records per widget the last full and partial update, the full update's parcelled size and any exception, then rethrows it.
- **Unlock & battery check → Widgets** lists each placed widget with its size options and host category, plus a **Redraw widgets** button. Copy report includes it and the version. Android ignores partial updates to a widget that never got a full one, so a widget that stays empty with "full update: never" or an error points at the full update.
- **Add the widget to the home screen** (`PinWidget`, in the widget settings → Troubleshooting and in the check): `AppWidgetManager.requestPinAppWidget` for `WeatherClock4x2`; its callback receiver (manifest, not exported) binds the new widget to Breezy's current location like `WeatherSettingsActivity` does (`WidgetUtils.updateWidgetOptions`, type 6), then redraws. It skips the drag-then-settings flow. Leather_Ad5088's One UI report (Galaxy S26 Ultra, Android 17) showed the dragged widget bound and receiving full updates but with size options 0 × 0, so One UI never laid it out. With v1.2.12-diag2 the widget showed on that phone. The clock log now also notes `SETTINGS #id type n from <caller>`, `PIN_REQUEST` and `PINNED #id`.

### Changes in v1.2.14

- **No answer is not "no locations":** `BreezyWeather.places` returns null when the provider doesn't answer. `OpenMeteoBridge.syncFromBreezy` then keeps the stored weather and retries after 5 s, 30 s and 2 min; an empty answer after a working sync must come twice. Rows carry a `placeId`, so one place's weather is never kept for another. One sync worker at a time.
- **Smali, `FlipAnim.hideFlaps`** (`hideNamed`, `resetGone`, `resetScale`): the `setScaleX`/`setScaleY`/`setTranslationY` calls are removed. Launchers before Android 12 reject them with an ActionException, and the whole widget with them.
- **Smali, two-digit hour:** `WeatherClock4x2ViewSingle.setHourValue` and `FlipClockTicker.buildTimeViews` ask `FlipStyle.leadingZero(Context)` before `if-ge hour, 10` and take the two-digit branch when it is true.
- **Set-back:** `FlipStyle.setBack` (pref `set_back`). Without it `FlipAnimV3.showNow` paints the right time at screen-on, and the unlock flip starts from the digits shown. `FlipAnimV3.catchUp` flips on when the minute changed during a flip. Full redraws from a sync wait for a running flip.
- **`WidgetLook.fit`** (Android 12+, called by `WidgetLog` for every update; since v1.2.15 only with the setting `fit_forecast`, off by default): with the forecast on and too little height, the root is laid out at the height it needs and scaled down to the widget's.
- **Widget background:** the weather panel has an id now (`search_go_btn`; the classic forecast glass `search_mag_icon`, both spare appcompat ids), faded with `setImageAlpha`. Rerun `build_weather_change.py` and `build_classic.py`.
