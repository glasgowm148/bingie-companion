# Bingie Companion

Combine **Continue Watching** from several add-ons, jump to another day in the TV guide or search Bingie by voice on Android TV. Choose the features you want for each Kodi profile.

[Install](#install-the-kodi-companion) · [Voice search](#voice-search) · [Continue Watching](#continue-watching) · [Live TV](#live-tv) · [Downloads](#downloads)

## Install the Kodi companion

1. If you already use [Bingie Experience](https://github.com/glasgowm148/skin.bingie#install), open **Skin settings → Companion setup**. For a fresh install, [add Bingie in File Manager](https://github.com/glasgowm148/skin.bingie#install) first. The skin and both Kodi add-ons use one source.
2. Choose **Install Bingie Companion** for the guide and widgets, or **Install both** for voice search. Confirm each Kodi prompt.
3. Choose **Configure Bingie Companion** to set up this profile. Repeat for any other profile where you want these features.

![Companion setup in Bingie with Install both, each individual install and the Android voice QR code](docs/screenshots/companion-setup.png)

**Missing Companion setup?** The screen arrived in Bingie **2.0.2.29** on Kodi 21 and **2.1.0.17 beta** on Kodi 22. Update the skin or open **Install from repository → Bingie Experience Repository → Program add-ons → Bingie Companion**. On Kodi 22, choose **Bingie Experience Beta Repository**. The earlier companion controls work from 2.0.2.16 on Kodi 21 and on compatible Piers builds.

For ordinary Home rows and typed search, follow the [Bingie setup guide](https://github.com/glasgowm148/skin.bingie/blob/main/docs/getting-started.md). These work without either companion.

## Voice search

You need Android 8.0 or later, a microphone, an Android speech provider and **both Kodi add-ons** on the same TV. You can use the on-screen mic without changing your Android assistant. Leave **Allow LAN access** off if you only want voice search.

1. **Install the Android app.** Scan the QR code or open the [voice setup page](https://glasgowm148.github.io/skin.bingie/voice/). Transfer the APK to the TV, or copy it from **Kodi File manager → Bingie → voice** to a folder Android can open. Open the APK in an Android file manager and approve the install.
2. **Set up Kodi Manager.** In **Companion setup → Configure Kodi Manager → Dashboard**, turn on **Allow voice search on this device when writes are off**. Leave **Enable writes** and **Allow LAN access** off if you only need voice on this TV. If the option is missing, update Kodi Manager to 0.7.46 or later. Note the port (normally `8765`) and the **Auth token**. If you don’t know the masked token, set a private random value and keep a copy. Changing it signs out existing clients. Select **OK**.
3. **Pair the TV app.** Select **Set up the Android voice app** and confirm. Enter the same port and token privately on the TV. Press **Back** once if the keyboard stays open, then **Down → Save on this TV**.
4. **Show the button.** Open **Configure Bingie Companion**, turn on **Enable Android voice helper** and save. Back in **Companion setup**, turn on **Show voice search button (Bingie Companion)**.
5. **Try a search.** From **a** on Bingie’s keyboard, press **Up** twice and select **Search by voice**. Allow the microphone when prompted. The final words appear in the normal results. Cancelling keeps your typed search.

![The two installed add-ons and the enabled Show voice search button setting on Android TV](docs/screenshots/voice-button.png)

**Using multiple profiles?** The Android app remembers one Manager token at a time. Voice works in the profile matching that token. Pairing a different profile replaces the saved token. Other profiles keep typed search.

**Privacy.** Your Android speech provider may send audio to its service. The TV app sends the recognised text to Kodi Manager on `127.0.0.1` after verifying its identity. Keep tokens out of screenshots, issues and chat.

<details>
<summary>Voice troubleshooting and the remote’s physical mic button</summary>

- If the button is missing, check both switches in step 4 in the active profile. You can also find the button setting under **Skin settings → Home screen layout → Search**.
- If search fails, check that Kodi Manager is running in that profile, the port and token match, and the profile allows voice requests. Versions before **0.7.43** lack the required identity check. Find the update under **Services → Kodi Manager** in the Bingie repository. Existing [Kodi Manager repository](https://glasgowm148.github.io/kodi-manager/) users can keep their update source.
- If Android reports no recogniser, check the TV’s speech service and microphone permission. Some speech providers need internet access.
- The remote’s physical mic button uses Android’s assistant selection. Changing it is optional. Record your previous assistant so you can restore it. On Shield firmware that exposes this only through ADB, experienced owners can use `adb shell cmd role add-role-holder android.app.role.ASSISTANT io.github.glasgowm148.kodivoice 0`.
- If you already use a custom helper, keep it selected in Companion settings. Its pairing procedure may differ.

</details>

## Continue Watching

1. In **Configure Bingie Companion → Continue Watching (this Kodi profile only)**, enter up to three video folder URLs. Choose existing progress folders from your add-ons or Kodi library (`plugin://` or `videodb://`). Start with one folder you know contains an unfinished title.
2. Point a Home widget at this combined folder.

   ```text
   plugin://script.bingie.companion/?mode=continue
   ```

3. Return to Home and check that the unfinished title appears. Add more source folders as needed. Each profile has its own sources and history.

The widget keeps the original playback links and resume points. For duplicates it prefers a resumable item. It omits completed titles without a resume point. With no sources configured, the row is empty.

<details>
<summary>How source failures and limits work</summary>

The combined folder cannot be one of its own sources. Each request runs the source add-on’s directory handler. Kodi returns up to 100 entries per source after the add-on builds its list. One failed source leaves the others available. If every source fails, the widget reports a failure so a temporary outage won’t be cached as an empty list.

</details>

## Live TV

Use your existing PVR client. In **Skin settings → Experience options**, select **Choose channel rows** and pick your groups. Cancelling leaves the old choices intact. The guide’s day picker uses Kodi’s **Future days to display** setting, up to seven days ahead, and keeps the same local time across daylight saving changes.

**Family mode** shows only groups you chose for that profile and hides unrestricted channel and history rows. Missing groups leave their rows empty. Use Kodi profile locks or your PVR client’s restrictions to control access.

## Downloads

The Bingie repository handles updates through Kodi. For a manual Kodi install, use **Add-ons → Install from zip file**. If prompted, allow **Unknown sources** for that step. Android installs the APK separately.

| Package | Download | When to use it |
| --- | --- | --- |
| `script.bingie.companion` 0.1.5 | [Kodi ZIP](https://github.com/glasgowm148/bingie-companion/releases/download/v0.1.5/script.bingie.companion-0.1.5.zip) | Main companion for Kodi 20+. Bingie’s menus target 21 and 22. |
| `io.github.glasgowm148.kodivoice` 0.1.2 | [Signed APK](https://github.com/glasgowm148/bingie-companion/releases/download/v0.1.5/kodivoice-0.1.2.apk) | Android voice input only. |
| `script.kodi.live.tv` 1.3.1 | [Coordinator ZIP](https://github.com/glasgowm148/bingie-companion/releases/download/v0.1.5/script.kodi.live.tv-1.3.1.zip) | Advanced two-profile installs only. Read the [requirements](#advanced-profile-coordinator) before replacing a helper. |

[Release notes and checksums](https://github.com/glasgowm148/bingie-companion/releases/tag/v0.1.5) · [NVIDIA Shield test results](docs/runtime-validation.md) · [Android emulator checks](https://github.com/glasgowm148/skin.bingie/actions/runs/53148027600)

## Advanced profile coordinator

You can skip this package for voice, widgets and guide navigation. The ordinary companion gives an existing coordinator priority. Otherwise it opens Kodi’s login screen on versions below 22 and explains the limitation on Kodi 22 and unrecognised builds.

The optional `script.kodi.live.tv` package shares the ID of older customised helpers. **Back up the existing helper and its add-on data before replacing it.** Stop playback before switching.

- **Kodi 21 and earlier.** The direct switch pauses and restores enabled PVR clients.
- **Android Kodi 22.0 Beta 2 and RC1.** Switching requires the separately built and privately configured [profile relaunch kit](https://github.com/glasgowm148/nvidia-MCP/tree/main/contrib/profile-relaunch). The coordinator checks the destination, locks, launcher token and files before stopping anything. It refuses locked profiles and unreviewed Kodi 22 builds. No launcher token or signing key ships here.

Only add-ons that include `profile_transition.py` take part in the shutdown handshake. If a participant fails to acknowledge the request, the switch is cancelled. Kodi handles ordinary add-ons normally. Provider patches and IPTV relay startup checks are maintained separately.

## Build and validate

Python 3.9 or later is sufficient for the tests and both Kodi ZIPs.

```sh
python -m unittest discover -s tests -q
python scripts/build.py
```

The source build of `script.bingie.companion` 0.1.5 creates `dist/script.bingie.companion-0.1.5.zip` and a SHA-256 checksum. The links above point to published packages. The unit tests use Kodi fakes. See the [runtime checks](docs/runtime-validation.md) for results from real hardware.

The Android app needs a JDK 11+, SDK build-tools 34.0.0 and platform android-30.

```sh
python android/voice-search/build.py --sdk /path/to/android-sdk --java-home /path/to/jdk
```

The build writes `output/voice-search/kodivoice-0.1.2.apk` and a checksum. Keep the signing key in `~/.local/share/bingie-companion/signing/` private. Updates need the original key. A local build or CI build with a different key cannot update the public APK in place.

The advanced coordinator includes its client DEX and Java and shell sources. Its server and build instructions are in the relaunch kit.

MIT license. Extracted from Kodi navigation and voice code maintained by glasgowm148. The [Bingie skin](https://github.com/glasgowm148/skin.bingie) retains its upstream credits and GPL v2 licence.
