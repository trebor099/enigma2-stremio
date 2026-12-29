# Stremio PL 0.8.0 — installation and setup

**English** | [Polski](INSTRUKCJA.md)

## Requirements

| Edition | Runtime | Latest test release | Source |
|---|---|---|---|
| Standard | Python 3.8+ | [0.8.0](https://github.com/trebor099/enigma2-stremio/releases/tag/v0.8.0) | [StremioPL/](StremioPL/) |
| Legacy | Python 2.7.9+ (2.7.18 preferred) | [0.8.0](https://github.com/trebor099/enigma2-stremio/releases/tag/legacy-v0.8.0) | [legacy/StremioPL/](legacy/StremioPL/) |

An Enigma2 image with opkg, the matching runtime and working HTTPS is required. Python 3.8+ (e.g. OpenPLi 10) is the standard build. Python 2.7.9+ (e.g. OpenATV 6.4) is Legacy; see [limitations](LEGACY.md). Both 0.8.0 packages are test releases; automated tests passed, physical receiver tests remain pending. A Real-Debrid account is optional and is needed only for RD sources. Local playback tests work without an account or internet access.

### Required packages

The 0.8.0 standard IPK declares these exact dependencies:

| Package (opkg) | Purpose |
|---|---|
| `enigma2` | Receiver interface and native player |
| `python3-core` | Python 3 runtime |
| `python3-json` | JSON responses from catalogue and service APIs |
| `python3-twisted-core` | Background network operations |
| `python3-netclient` | HTTP and HTTPS client modules |
| `python3-netserver` | Loopback web configuration server |
| `python3-crypt` | Hashing and checksum verification |
| `python3-compression` | Compressed responses and subtitles |
| `ca-certificates` | TLS certificate verification |

**Legacy (Python 2.7) required packages:** `enigma2`, `python-core`, `python-json`, `python-twisted-core`, `python-netclient`, `python-crypt`, `python-compression`, `ca-certificates`. No Python 3 packages or web server are required by Legacy. The standard build additionally recommends `python3-twisted-web` for OpenWebif integration.

opkg resolves missing required packages from the receiver's configured package feeds during installation. Related dependencies may also be installed. If a required package cannot be resolved, installation can fail. No external feed is added.

### Recommended players

| Package (opkg) | Purpose |
|---|---|
| `enigma2-plugin-systemplugins-serviceapp` | Enables external service players |
| `gstplayer` | GStreamer-based player, service type 5001 |
| `exteplayer3` | External player, service type 5002 |

These packages are declared in Recommends. opkg normally installs missing recommendations when available and when recommendations are enabled. Service type 4097 uses the image's native streaming player and requires no additional player from this table. Modes 5001 and 5002 require ServiceApp and the corresponding player. Switch modes using the blue button. Codec support depends on the receiver and image.

### Check the receiver's installed packages

Run this command on the receiver via SSH.

```sh
opkg list-installed | grep -E '^(enigma2|python3-core|python3-json|python3-twisted-core|python3-netclient|python3-netserver|python3-crypt|python3-compression|ca-certificates|enigma2-plugin-systemplugins-serviceapp|gstplayer|exteplayer3) '
```

For Legacy instead use `opkg list-installed | grep -E '^(enigma2|python-core|python-json|python-twisted-core|python-netclient|python-crypt|python-compression|ca-certificates|enigma2-plugin-systemplugins-serviceapp|gstplayer|exteplayer3) '`. A missing line means the corresponding package was not listed as installed. To check whether the optional players are available from the system feeds, run the following.

```sh
opkg update
opkg list | grep -E '^(enigma2-plugin-systemplugins-serviceapp|gstplayer|exteplayer3) '
```

If all three packages are available and you want to install the optional players manually, run:

```sh
opkg install enigma2-plugin-systemplugins-serviceapp gstplayer exteplayer3
```

If only some are available, install the available missing packages individually. Package names and availability can differ between images. The SSH installation procedure also requires wget, mktemp and sha256sum on the receiver. If HTTPS downloads fail due to missing CA certificates, install ca-certificates from your image's feeds before downloading the IPK.

## Install or update directly from GitHub over SSH

Connect to the receiver as root (replace RECEIVER_IP with its IP address).

```sh
ssh root@RECEIVER_IP
```

Close the plugin before updating and back up your receiver settings. Run the automatic installer on the receiver as root:

```sh
cd /tmp &&
wget -O stremiopl-install.sh https://raw.githubusercontent.com/trebor099/enigma2-stremio/main/install.sh &&
sh /tmp/stremiopl-install.sh
```

The script selects the runtime used by Enigma2 (Python 3 or Legacy); if identification is ambiguous it stops rather than guessing. It downloads the matching release and checksum, verifies SHA-256 and uses opkg to install missing required dependencies. If a feed refresh fails, it tries existing indexes. If installation or verification fails, it stops. It never replaces system Python or changes feeds. Both packages use the same opkg package name; do not install both. The script requires opkg, wget, sha256sum, mktemp and awk.

For manual downloads, use the matching release in the table: `StremioPL_0.8.0_all.ipk` (Python 3) or `StremioPL_0.8.0_py2_all.ipk` (Legacy), plus its own SHA256SUMS. Verify the checksum before running opkg install. Do not use force-depends or disable TLS verification.

Restart the Enigma2 GUI after successful installation and after recordings finish. Settings, token, history and resume data remain under /etc/enigma2. Open Stremio PL from the plugin menu. Older stable version 0.6.6 remains available in [Releases](https://github.com/trebor099/enigma2-stremio/releases).

For rollback, archived packages are [Python 3 0.7.5](https://github.com/trebor099/enigma2-stremio/releases/tag/v0.7.5), [Legacy 0.7.7](https://github.com/trebor099/enigma2-stremio/releases/tag/legacy-v0.7.7) and [stable Python 3 0.6.6](https://github.com/trebor099/enigma2-stremio/releases/tag/v0.6.6). Use the matching IPK and its checksum; the main automatic installer always selects the current version. Old branch-based preview URLs are retired.

## Update from the plugin menu

On Python 3 0.7.5 or Legacy 0.7.6+ (including 0.7.7), open **Settings → Check for updates**. From version 0.4.10, the current version is shown in the top-right corner of the plugin screens. The update option itself has no version number. After a successful installation, the header shows the newly installed version and indicates that a restart is required. Each variant checks only its own release channel (`v...` for Python 3, `legacy-v...` for Python 2.7), including newer test releases that are explicitly labelled, and asks for confirmation before downloading and installing. It checks the SHA-256 checksum first. Starting with 0.4.9, the updater also attempts to refresh the package lists before installation. Keep power connected during installation. Once installation succeeds, confirm the restart prompt to restart the Enigma2 graphical interface using the receiver’s native restart dialog. The default answer is No. You can postpone restarting until recordings finish and select Check for updates again or restart from the power menu. Account and language settings remain on the receiver.

## Language and account

New installations start in English. Select **Settings → Language** and press OK to switch to Polish. Choose **Ustawienia → Język** to switch back. Updates preserve a saved choice in `/etc/enigma2/stremiopl.language`. The information card uses the plugin language when available; the catalogue and receiver menus keep their own language.

The plugin reads a personal Real-Debrid token from `/etc/enigma2/stremiopl.token`. Create this file securely on the receiver and restrict permissions with `chmod 600 /etc/enigma2/stremiopl.token`. Never publish or share the token. Select Connect Torrentio RD under Settings and confirm the warning. The token is sent to Torrentio in its HTTPS request URL. Choose **Test Real-Debrid connection** to verify the account. Disconnect turns off Torrentio RD and the Real-Debrid connection test but retains the token on the receiver for reconnection. Other enabled add-ons remain independent. If no compatible provider is enabled, the plugin offers to open add-on or connection settings instead of showing an empty list. Torrent-only sources are not directly playable.

## Media language and add-ons (0.5.1)

In **Settings → Subtitle language** and **Preferred audio**, choose Automatic (decoder language), a specific language, or All languages / No preference. The plugin UI language remains independent. Online subtitle search supports movies through OpenSubtitles. Embedded subtitle and audio preferences are applied once when tracks are available; manual selection is still available. If no matching track exists, the player retains its normal audio/subtitle behavior. Settings are saved in /etc/enigma2/stremiopl.media.json (mode 600).

In **Settings → Stremio add-ons → Add Stremio manifest**, enter the configured HTTPS manifest.json address (stremio:// is converted to HTTPS). Confirm the trust warning. Select a saved provider to test, enable, disable, or remove it. Select the stream provider after choosing a film or episode. Only direct HTTPS streams for IMDb movie/series IDs are currently supported; torrent-only entries, external web players, archive links, and sources requiring custom proxy headers are not supported. Catalog/meta/subtitle resources from third-party manifests and dedicated AllDebrid/Premiumize/TorBox account API clients are not implemented. Those services may work with compatible configured add-ons, but have not been tested. OpenSubtitles and the existing Torrentio RD integration remain separate. Use only media you are authorized to access.

Manifest URLs can contain private credentials; they are stored locally in /etc/enigma2/stremiopl.addons.json (mode 600). Use trusted providers only, avoid sharing configuration or playback URLs, and do not publish account data or logs. Add-ons receive selected title IDs only when selected. The plugin does not share the existing RD token with additional providers.

### Test a manifest without an account

Use the project's read-only test manifest:

```text
https://raw.githubusercontent.com/trebor099/enigma2-stremio/main/tests/manifest/manifest.json
```

1. In **Settings → Stremio add-ons → Add Stremio manifest…**, enter the address and confirm.
2. Select the saved `raw.githubusercontent.com` provider, then **Test add-on connection**. It should report **Add-on connection OK.**
3. Return to the home screen and search for **The Kid (1921)** (IMDb `tt0012349`). The title is used solely as a test identifier; the fixture plays a short [CC0 MDN example video](https://interactive-examples.mdn.mozilla.net/pages/tabbed/video.html), not the movie.
4. Select the test provider and **HTTPS source 1**. Confirm that the MP4 sample plays; no RD or other debrid account is needed. Use Settings → Local MKV and MP4 player test to check the built-in MKV and audio samples separately.
5. Disable the add-on and confirm it is no longer offered, then re-enable it and check persistence after restarting Enigma2. Remove it when finished.

For a real account-backed provider such as AllDebrid, configure a trusted compatible Stremio add-on with your own account, then copy its configured manifest URL into StremioPL. No separate AllDebrid API client is required for add-ons returning direct HTTPS media links. Do not copy your manifest URL into public issues or messages. A successful connection test verifies only the manifest; provider-specific playback, resolver URLs, and any account-dependent functionality still require testing. Do not add a manifest containing credentials unless you trust the provider.

## Web configuration (Python 3 only)

Legacy has no OpenWebif or standalone web panel. Use the TV plugin or SSH for Legacy configuration and updates.

The optional PL/EN web panel shares settings with the TV plugin. After sign-in, Current configuration shows the saved interface language, subtitle and audio preferences, player, RD activation and token status, and add-on counts. The add-on list shows saved manifests, their enabled state and supported media types; private configuration paths and tokens remain hidden. Use the test buttons to check live connectivity. Choose OpenWebif HTTPS (see below) or the standalone SSH fallback. The standalone server listens only on receiver loopback and never starts at boot. Temporary pairing and SSH sessions expire after 15 minutes and stop when the plugin is closed. Authenticated OpenWebif HTTPS access follows its own server-side session and does not require the TV plugin to remain open.

1. On the TV choose **Settings → Web configuration → SSH tunnel fallback**. Note the eight-digit access code and keep the plugin open.
2. On the computer run the following command, replacing RECEIVER_IP with the receiver's IP. Keep the SSH terminal open.

```sh
ssh -N -L 127.0.0.1:8765:127.0.0.1:8765 root@RECEIVER_IP
```

3. Open `http://127.0.0.1:8765/` in a browser on the same computer. Sign in as `stremio` using the code displayed on the receiver.
4. Save the interface language, subtitle/audio preferences and player mode. Manage trusted manifests, replace the RD token or enable/disable/test RD, and check for updates. Saved credentials are not displayed. Authenticated web updates and GUI restart are described below. Reopen the TV plugin to refresh its settings.
5. Close the plugin or select Web configuration again and stop the server. Close the SSH terminal.

The SSH tunnel encrypts the connection. Do not expose port 8765 to the LAN or internet, bypass authentication, or forward it on your router. A telephone requires a trusted SSH client supporting local forwarding. If the panel cannot start, verify `python3-netserver`, port 8765, and SSH local-forwarding support.

### Update and restart from the browser

Starting with 0.6.3, the authenticated web panel has an **Updates** section. Select **Check for updates**, confirm the displayed release and select **Install update**. The installation runs in the background and the progress page refreshes automatically. It checks SHA-256, installs with opkg and verifies the installed version. Do not disconnect power. If the panel session expires or the browser is closed, let the installation finish before reopening the panel.

After a verified installation, the panel shows the installed version and **Restart Enigma2**. Confirm explicitly to restart only the Enigma2 GUI, not the entire receiver. The native restart mechanism protects recordings and other receiver activities; depending on the image, it may show a warning on the TV. If a restart is blocked, try again later. A restart ends the web session; reconnect to OpenWebif HTTPS and sign in again if required. For temporary PIN access, reopen Web configuration on the receiver. If installation fails, the error is displayed and no restart is offered.

If the old web panel cannot install updates, first use the TV plugin or the SSH installer.

### OpenWebif

OpenWebif has an [external web-resource registration mechanism](https://github.com/E2OpenPlugins/e2openplugin-OpenWebif/blob/master/plugin/httpserver.py). The optional extension registers the path `/stremiopl` via that mechanism; it does not overwrite existing OpenWebif files. After installing, restart Enigma2. Open `http://RECEIVER_IP/stremiopl` to check registration (an HTTPS-required message is expected). Enable HTTPS in OpenWebif using a trusted certificate. Enable HTTPS authentication in OpenWebif and sign in normally. From the OpenWebif menu, choose **Extras → StremioPL**. The configuration panel opens in a new tab; the HTTPS path `/stremiopl` also remains available. The menu entry uses OpenWebif's external GUI registration metadata (supported classic and responsive interfaces). From 0.6.5, a verified server-side OpenWebif login opens the panel directly, without a separate PIN or the StremioPL 15-minute timeout. If HTTPS authentication is disabled, or the image does not expose a verified login session, choose **Settings → Web configuration → OpenWebif HTTPS** on the receiver and enter the temporary access code. Plain HTTP always serves an informational notice, never configuration or a credential form. **Stop web panel** on the TV disables both paths until re-enabled from the TV or Enigma2 restarts. The SSH fallback remains available. Registration and certificate setup require physical testing on OpenPLi/OpenATV.

### Torrentio without a premium account

Choose **Settings → Stremio add-ons → Add Torrentio without account** (also in the web panel) and confirm the trust prompt. This adds the public manifest without passing the RD key. Only compatible direct HTTPS sources are playable. When the add-on returns torrent-only `infoHash` sources, a separate streaming engine is required. Version 0.8.0 does not include or install such an engine; premium-free torrent playback is not implemented. Use authorized media only.

## Information card and watch history (0.8.0)

On movie, series or episode lists, press yellow to open the scrollable information card. The description follows the plugin UI language (PL/EN), using the public TMDB add-on at `tmdb.elfhosted.com` with the selected IMDb identifier. If no localized description is returned, the English Cinemeta fallback is labeled. Available fields depend on the provider. The card displays text; posters remain on title lists. Arrow keys scroll, OK selects sources/episodes, EXIT closes the card and red changes watched status for a movie or episode. Yellow still opens audio selection during playback.

The home menu contains **Continue watching** and **Watch history**. [OK] indicates watched and [>] indicates started. Each episode has its own progress, and red on the episode list selects the first unwatched episode. A title is automatically marked watched after reaching 90% of a known duration; unknown-duration media can be marked manually. Cancelling loading does not mark a title watched. History is local in `/etc/enigma2/stremiopl.watched.json`; existing bookmarks stay in `/etc/enigma2/stremiopl.resume.json`. Old bookmarks without titles may display an IMDb ID. History is not synchronized to a Stremio account or other receivers.

## Check playback

Under Settings, choose the local MKV and MP4 player test. Try the installed player modes, confirm picture and sound, and use your remote's audio and subtitle controls. A local test cannot establish whether a particular online file or codec will play.

## Troubleshooting

If earlier updates report success but still display the old version after restarting, stale Python bytecode may be responsible. Version 0.4.10 introduces distinct source timestamps and removes cached bytecode from the plugin's own directory during installation. On an affected receiver, run the following over SSH and then restart the Enigma2 graphical interface.

```sh
opkg list-installed | grep '^enigma2-plugin-extensions-stremiopl '
cd /usr/lib/enigma2/python/Plugins/Extensions/StremioPL &&
find . -type f -name '*.pyc' -exec rm -f {} \; &&
python3 -B -c 'import version; print(version.VERSION)'  # standard; use python2.7 for Legacy
```

Starting with 0.4.10, future in-plugin updates verify the installed package and source version. Package-manager output is kept locally in `/tmp/stremiopl-update.log` (root-only). Review the log and redact any private feed URLs before sharing it.


HTTP 429 can indicate a rate limit. Wait before retrying. HTTP 451 is an access refusal reported by the provider for a particular request. A working source on another device does not establish that the requests are identical. Avoid posting tokens, private streaming URLs or account data in logs or issues.

To remove the plugin run `opkg remove enigma2-plugin-extensions-stremiopl`. User configuration files may remain under /etc/enigma2.
