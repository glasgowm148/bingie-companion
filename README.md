# Bingie Companion

Optional, reusable companions for [Bingie Experience](https://github.com/glasgowm148/skin.bingie).
The skin owns its controls; these packages provide Android voice input, guide navigation and
profile-local widgets. No accounts, channel lists, personal profiles or content providers are bundled.

**[Download Bingie Companion 0.1.4 beta](https://github.com/glasgowm148/bingie-companion/releases/download/v0.1.4/script.bingie.companion-0.1.4.zip)** · [All assets and checksums](https://github.com/glasgowm148/bingie-companion/releases/tag/v0.1.4)

Start with the Kodi companion. Only voice input needs the Android app and Kodi Manager.
The separate profile coordinator is for advanced setups. Spoken recognition still needs a
real TV test.

| Package | Use |
| --- | --- |
| `script.bingie.companion` 0.1.4 | On-screen voice action/setup, guide day picker, configurable PVR rows, native profile-screen fallback below Kodi 22, and optional Continue Watching widgets; Kodi 20+ |
| `io.github.glasgowm148.kodivoice` 0.1.2 | Android voice app with private on-TV configuration, Kodi Manager identity check and speech-provider feedback |
| `script.kodi.live.tv` 1.3.1 | Advanced two-profile coordinator extracted from existing code; Android Kodi 22 relaunch requires the reviewed setup described below |

## Install the Kodi companion

1. Check your [Bingie Experience version](https://github.com/glasgowm148/skin.bingie#install).
   These controls need 2.0.2.16 or newer on Kodi 21, or the [Piers beta](https://github.com/glasgowm148/skin.bingie/tree/piers#install) on Kodi 22.
   Back up your layout before switching forks.
2. In Bingie **2.0.2.29** (Kodi 21) or **2.1.0.17 beta** (Kodi 22) and later, open
   **Skin settings → Companion setup**. Choose **Install Bingie Companion** or **Install both**
   to include Kodi Manager. Both use the [Bingie File Manager source](https://glasgowm148.github.io/skin.bingie/).
   On older skins, open **Program add-ons → Bingie Companion** in the Bingie repository.
   For manual installation, copy the [companion ZIP](https://github.com/glasgowm148/bingie-companion/releases/download/v0.1.4/script.bingie.companion-0.1.4.zip)
   to a location Kodi can open and select it under **Add-ons → Install from zip file**.
   If prompted, enable **Settings → System → Add-ons → Unknown sources** for the install.
   Existing navigation helpers keep priority.
3. Enable only the features you want in **Configure Skin → Experience options** or **Search**.
   Without the companion, normal typed search, Kodi's guide and the skin's standard controls remain.
   Enable the Kodi companion separately in each profile where you want it; other profiles keep
   their existing fallback and voice choices.

For ordinary widgets and typed search, see [Set up Bingie with your video add-on](https://github.com/glasgowm148/skin.bingie/blob/main/docs/getting-started.md).

See [reference Shield validation](docs/runtime-validation.md) for the tested behavior and the
remaining spoken-recognition acceptance checks.

For channel rows, choose **Choose channel rows** in Experience options. The picker uses the paths
returned by Kodi's local VFS, including the actual group identifier. Cancelling leaves all rows unchanged.
Settings are per Kodi profile. **Family mode** displays only the explicitly chosen rows and hides
unrestricted channel/history rows; missing configuration leaves those rows empty. It is a UI filter,
not a substitute for Kodi profile locks or your PVR client's access controls.

## Voice search

Open **Skin settings → Companion setup** and install both add-ons. If you already have
Kodi Manager 0.7.42 or earlier, update it first. You can find it under **Services → Kodi Manager**
in the Bingie repository. Existing [Kodi Manager repository](https://glasgowm148.github.io/kodi-manager/)
users can keep their current update source.
A separate computer or LAN access is unnecessary for on-device voice input.

Voice requires Android API 26+, a microphone, a speech-recognition service and
[Kodi Manager](https://github.com/glasgowm148/kodi-manager) **0.7.43+** on the same TV, with Kodi
Manager's **Enable writes** turned on (voice search is a write route; with writes off it is refused).
The app verifies Kodi Manager's identity before it sends the token, so older Kodi Manager versions
are refused. A speech provider may need an internet connection. Other platforms keep typed search.

The app stores one token, so voice search works only in the Kodi profile whose Kodi Manager token
was entered; other profiles keep typed search. Entering another profile's token replaces the stored one.

1. Scan the QR code in **Companion setup** or open the [voice setup page](https://glasgowm148.github.io/skin.bingie/voice/).
   Install the [signed Android voice app](https://github.com/glasgowm148/bingie-companion/releases/download/v0.1.4/kodivoice-0.1.2.apk)
   on the TV using Android's package installer. It uses its own package ID, leaving
   an existing custom voice app and your current system assistant in place.
2. Open **Configure Kodi Manager → Dashboard**. Enable writes and leave LAN access off for voice.
   Note the port (normally 8765). If you don’t know the masked **Auth token**, set a private random
   value and keep a copy. Changing it signs out existing clients. Select **OK**.
   Choose **Set up the Android voice app** in Companion setup. Enter the same port and token
   privately on the TV. If the keyboard stays open, press **Back** once to dismiss it. Press
   **Down** and select **Save on this TV**.
3. In **Bingie Companion → Configure**, turn on **Enable Android voice helper**.
   Back in **Companion setup** (or **Skin settings → Home screen layout → Search**), enable
   **Show voice search button (Bingie Companion)**. Open Bingie's search keyboard.
   From the letter **a**, press **Up** twice and select **Search by voice**.
4. Allow the microphone when Android asks. Listening, partial recognition and errors appear in the
   voice overlay; the final words populate Bingie's existing search results through Kodi Manager.
   Cancelling or a recognition failure leaves typed search intact. Starting from the on-screen mic
   never changes your assistant role.

The remote's physical mic button is a separate opt-in: select this app as Android's assistant if
your TV supports that choice. On Shield firmware that only exposes this through ADB, an experienced
owner can use `adb shell cmd role add-role-holder android.app.role.ASSISTANT
io.github.glasgowm148.kodivoice 0`. Record your previous assistant before changing it and restore that
choice to undo. No installer or skin code grants permissions or takes this role automatically.

**Speech privacy:** audio is handled by the selected Android speech provider, commonly Google's
service, and may be transmitted to that provider. Recognized text goes to Kodi Manager on
`127.0.0.1` with bearer authentication. This project does not operate a speech or telemetry service.
Do not put tokens in issue reports, screenshots or chat. The setup screen blocks screenshots.

Existing custom helper packages can be selected in Companion settings. They retain their own setup
procedure. Do not uninstall or replace a working helper during a skin-only upgrade.

## Continue Watching

Add the widget folder:

```text
plugin://script.bingie.companion/?mode=continue
```

In this add-on's settings, configure up to three video-folder URLs from add-ons you already use
(`plugin://` or `videodb://`). Each source must already provide the appropriate Continue Watching
listing. The widget rejects its own URL as a source to prevent recursive requests.
No source is selected automatically. Requests run those add-ons' directory handlers.
Original playback URLs and resume points are retained. Duplicates prefer a resumable item; completed
items without a resume point are omitted. A failed source does not erase another source's results.
If every configured source fails, the directory reports failure rather than caching a false empty list.
Each source's reply is capped at 100 entries. Kodi applies that cap after the source add-on has built
its whole listing, so it limits the reply size, not the source's work or response time.
The add-on never imports another profile's settings or watch history.

## Advanced profile coordinator

The [advanced coordinator ZIP](https://github.com/glasgowm148/bingie-companion/releases/download/v0.1.4/script.kodi.live.tv-1.3.1.zip)
is optional and retains the existing helper ID for compatible integrations.
Do not install it over an existing customized helper merely to get voice search; the main companion
does not need it. Back up the existing helper and its add-on data before any deliberate replacement.

Its cooperative profile-switch protocol is reused from the maintained navigation code. Only add-ons
that opt in by shipping `profile_transition.py` in their installed folder are asked to drain and
awaited; a participant's missing acknowledgement cancels the switch. Stock add-ons are neither awaited
nor disabled/re-enabled during recovery; Kodi stops them normally. Before stopping anything, the
relaunch path checks the destination profile, its lock, the launcher token and the helper files.
On the direct path (Kodi 21 and earlier) every enabled PVR client is paused and restored; no
particular PVR add-on is required.
On Android Kodi 22.0-BETA2/RC1 it also requires the separately built, privately configured
[profile-relaunch kit](https://github.com/glasgowm148/nvidia-MCP/tree/main/contrib/profile-relaunch).
No launcher token or helper signing key is shipped here. Locked profiles are refused by the relaunch
path. Other Kodi 22 builds are refused until reviewed; native profile loading is never attempted there.
Playback must be stopped first. The ordinary companion preserves an existing coordinator and otherwise
uses Kodi's native login screen on every Kodi below 22; on Kodi 22 and unrecognised builds it explains
the limitation and cancels.

Provider/account patches, IPTV relay startup checks and reliability diagnostics remain outside these
packages. The guide and day picker work with the PVR client configured by the owner.

## Build and validate

Python 3.9+; no third-party Python packages are needed for unit tests or Kodi ZIP builds:

```sh
python -m unittest discover -s tests -q
python scripts/build.py
```

The build is deterministic: it recreates the two Kodi ZIPs in `dist/` and does not contact Kodi
or the network. Run it after changing add-on files, then inspect the generated checksums before
publishing. Unit tests use Kodi fakes only; they do not prove behavior on a real Shield.

The Android build also needs a JDK 11+ and Android SDK build-tools 34.0.0 / platform android-30:

```sh
python android/voice-search/build.py --sdk /path/to/android-sdk --java-home /path/to/jdk
```

The day picker offers today plus the number of future days set in Kodi's guide settings
(**Future days to display**, at most seven) and keeps the same local time across daylight-saving changes.

The main outputs are `dist/script.bingie.companion-0.1.4.zip` and
`output/voice-search/kodivoice-0.1.2.apk`. Each has an adjacent SHA-256 file.
A self-signed build uses a different key, so it cannot update the release APK in place.
The voice app's signing key is generated outside the repository in
`~/.local/share/bingie-companion/signing/`. Keep it privately for future signed updates.
CI-generated APKs use disposable keys and are compile checks, not release updates.
The advanced coordinator's client DEX and Java/shell sources are included; its matching Android
server and build procedure live in the linked relaunch kit.

MIT license. Extracted and generalized from locally maintained Kodi navigation/voice code by
glasgowm148. The Bingie skin remains separately GPL v2 licensed with its upstream attribution.
