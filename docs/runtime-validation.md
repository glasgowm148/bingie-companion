# Bingie Companion test results

## NVIDIA Shield running Kodi 22 RC1 on 2 January 2027

A clean Kodi profile installed Bingie 2.1.0.20, TMDb Bingie Helper 1.0.3.5, Companion 0.1.5 and Kodi Manager 0.7.46 from a staged repository. The four downloaded ZIPs matched the release candidates.

- Cancelled **Install both** and verified that neither companion was present. Confirmed each prompt on the next attempt. Both add-ons and the voice setting survived a restart.
- Combined two synthetic Continue Watching folders. The widget kept two same-title films from different years and two episodes without numbers. It preferred the duplicate with a 120-second resume point, preserved the original targets and skipped a finished film.
- Decoded the setup QR code at 3840 × 2160. Reached the voice button with two presses of **Up**. An authenticated test phrase appeared in Bingie after enabling voice on this device. LAN access and dashboard edits stayed off. Manager rejected requests without authentication and refused history edits.

We left the microphone off. These checks cover delivery of recognised text and do not measure speech recognition.

## Shield and emulator checks on 1 January 2027

On an NVIDIA Shield running Kodi 22 RC1, a clean Kodi installation used the [public File Manager source](https://glasgowm148.github.io/skin.bingie/) and the Kodi 22 beta repository.

- Bingie 2.1.0.17 loaded without either add-on. Cancelling the first prompt left both absent. Confirming both installed Companion 0.1.4 and Kodi Manager 0.7.45. The versions and voice button setting survived a restart.
- Kodi Manager required authentication, left LAN access off and refused search requests until writes were enabled in the test profile.
- The QR code decoded from the 4K screen. Kodi File Manager copied the signed APK with the expected checksum. Android accepted an in-place update from 0.1.0 to 0.1.2 with the same signer. The default assistant stayed unchanged.
- Two presses of **Up** from **a** reached the voice button. A test phrase sent directly through Kodi Manager appeared verbatim in Bingie. The Shield microphone stayed unused.

Separate [Android emulator runs on Kodi 21 and 22](https://github.com/glasgowm148/skin.bingie/actions/runs/53148027600) passed a fixed speech response through the signed app to Bingie. Live speech and the remote’s physical mic button still need human testing.

## Reference Shield beta validation

Date: 2026-10-17. Kodi 22.0-RC1, Bingie Experience 2.0.2.16, Kodi companion 0.1.1,
Android voice app 0.1.0. The pre-existing navigation coordinator and Android assistant were
retained. A verified stopped-Kodi backup preceded installation. Device settings, logs, screenshots,
credentials and profile data are private and are not included in this repository.

Observed on the reference TV:

- Stock search remains available with the companion disabled. The optional microphone appears
  when enabled, can be reached from the keyboard, and launches Android's microphone permission prompt.
- Cancelling that prompt preserves the search text and leaves the original assistant unchanged.
- A comma-containing query reaches Bingie's existing search view through Kodi Manager. This tests
  the search API and UI; it does not establish speech recognition.
- The skin's setup action opens the Android configuration activity through its resolved launcher.
- The channel-row picker reads actual local VFS groups. Cancelling after the first choice preserves
  all saved rows. The normal TV guide opens.
- The Continue Watching plugin returns an empty directory without configured sources, and runs
  with an explicitly configured library source. Provider resume/deduplication edge cases are covered
  by the unit tests; a third-party provider history merge was not exercised on the TV.
- Both existing profiles retain their channel configuration and family-mode choices through the
  existing coordinator's restart path. The extracted advanced coordinator 1.3.0 was not installed
  over that working helper; its validation remains source/fake-Kodi based.
- An adult-only source and voice opt-in were absent from the other profile. The newly installed
  companion was disabled there by default; it was temporarily enabled to verify its unconfigured
  Continue Watching directory was empty, then returned to its previous disabled state.
- A local video passed play, pause, resume, OSD opening, Back from the OSD retaining pause, and
  Back from fullscreen stopping playback. The test video and temporary source/search data were
  removed, and the starting profile was restored on Home.

Still requires a human with the remote: spoken recognition, partial/final words, recognition timeout,
physical microphone behavior and delivery from recognized speech. Microphone access was cancelled
in the permission-path test. The new app does not automatically take the assistant role or grant itself
permissions. Kodi 21 and other Kodi 22 builds were not validated on this device.

## December 2026 automated checks

- Installed Kodi companion 0.1.4 with the skin on clean Linux profiles in Kodi 21.3 and 22 RC2.
- Installed Android app 0.1.2 in a landscape Android 11 emulator. Tested the first launch from
  the voice action, a masked field, D-pad navigation, saving and reopening, the microphone
  permission prompt and readable confirmation at standard and 155% text size.
- Run **Actions → Validate companions → Run workflow** for the emulator checks. Push checks
  build both Kodi packages, run the Python suite and compile and verify the Android APK.

The automated checks used synthetic data. The advanced coordinator remains covered by unit tests.

## Shield retest on 31 December 2026

In an isolated Kodi 22 RC1 installation on Android 11, Companion 0.1.4 and Kodi Manager 0.7.45
ran with Bingie 2.1.0.9. The on-screen microphone opened Android's speech service twice.
It returned no match. The test used the 0.1.2 app code under a separate package ID so the
installed app and system assistant could stay in place.

After updating Bingie to 2.1.0.10, the D-pad moved both ways between the voice and keyboard
settings. Text sent to Manager's voice endpoint reached Bingie's results. With Companion
disabled, entering a title on the on-screen keyboard still worked.

A person speaking into the remote, delivery of recognized speech and the remote's physical
microphone button still need a separate test.
