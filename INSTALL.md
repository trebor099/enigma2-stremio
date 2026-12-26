# Installation and setup

**English** | [Polski](INSTRUKCJA.md)

## Requirements

A Python 3 Enigma2 image with opkg, the Python JSON and Twisted core packages, internet access, and a Real-Debrid account for RD streams are required. Local playback tests work without an account or internet access. OpenPLi 10 has been used in development. OpenATV has not yet been verified on a receiver, so installation and playback cannot be guaranteed there.

The IPK declares required Python packages, TLS certificates and Twisted as dependencies. opkg checks installed packages and resolves missing dependencies from the receiver's configured feeds. ServiceApp, GstPlayer and ExtePlayer3 are recommended packages. opkg normally installs these when available and recommendations are enabled. Missing optional players do not prevent installation. A newer version of an already-installed component is not required by the plugin. No third-party feed is added.

Use the blue button to switch modes. Service mode 4097 uses the image's streaming player. Modes 5001 and 5002 depend on a working ServiceApp and compatible external players. Available modes and supported audio/video codecs vary by image and receiver.

## Install or update directly from GitHub over SSH

Connect to the receiver as root (replace RECEIVER_IP with its IP address).

```sh
ssh root@RECEIVER_IP
```

Close the plugin before updating. Paste the following block into the receiver's SSH session. It downloads the selected release and checksum over HTTPS, verifies the package and installs it using opkg. No separate file transfer is needed.

```sh
(
  version=0.4.9
  base="https://github.com/trebor099/enigma2-stremio/releases/download/v$version"
  package="StremioPL_${version}_all.ipk"
  dir=$(mktemp -d /tmp/stremiopl.XXXXXX) || exit 1
  trap 'rm -rf "$dir"' EXIT
  cd "$dir" || exit 1
  wget -O "$package" "$base/$package" &&
  wget -O SHA256SUMS "$base/SHA256SUMS" &&
  sha256sum -c SHA256SUMS &&
  opkg update &&
  opkg install "./$package" &&
  opkg list-installed | grep '^enigma2-plugin-extensions-stremiopl '
)
```

The same block installs the plugin for the first time or updates an older version. For a future release, change the version number to the one listed in [Releases](https://github.com/trebor099/enigma2-stremio/releases). The current release is a pre-release, so the version is explicit. Do not remove the old package first. Settings, token and resume data are stored separately under /etc/enigma2.

If checksum verification fails, the block stops before installation. If sha256sum is missing, install the appropriate checksum utility for your image before continuing. Restart the Enigma2 graphical interface after recordings have finished. Open Stremio PL from the plugin menu.

## Update from the plugin menu

Starting with version 0.4.7, open **Settings → Check for updates**. The current version is shown next to the option. The plugin checks published releases, including newer test releases that are explicitly labelled, and asks for confirmation before downloading and installing. It checks the SHA-256 checksum first. Starting with 0.4.9, the updater also attempts to refresh the package lists before installation. Keep power connected during installation. Once installation succeeds, restart the graphical interface from the receiver's power menu after ongoing recordings finish. Account and language settings remain on the receiver.

## Language and account

New installations start in English. Select **Settings → Language** and press OK to switch to Polish. Choose **Ustawienia → Język** to switch back. Updates preserve a saved choice in `/etc/enigma2/stremiopl.language`. Provider metadata and receiver menus keep their own language. Online subtitle search currently targets Polish.

The plugin reads a personal Real-Debrid token from `/etc/enigma2/stremiopl.token`. Create this file securely on the receiver and restrict permissions with `chmod 600 /etc/enigma2/stremiopl.token`. Never publish or share the token. Select Connect Torrentio RD under Settings and confirm the warning. The token is sent to Torrentio in its HTTPS request URL. Choose **Test Real-Debrid connection** to verify the account. Disconnect turns off Torrentio RD but retains the token on the receiver.

## Check playback

Under Settings, choose the local MKV and MP4 player test. Try the installed player modes, confirm picture and sound, and use your remote's audio and subtitle controls. A local test cannot establish whether a particular online file or codec will play.

## Troubleshooting

HTTP 429 can indicate a rate limit. Wait before retrying. HTTP 451 is an access refusal reported by the provider for a particular request. A working source on another device does not establish that the requests are identical. Avoid posting tokens, private streaming URLs or account data in logs or issues.

To remove the plugin run `opkg remove enigma2-plugin-extensions-stremiopl`. User configuration files may remain under /etc/enigma2.
