# Installation and setup

## Requirements

A Python 3 Enigma2 image with opkg, the Python JSON and Twisted core packages, internet access, and a Real-Debrid account are required. OpenPLi 10 has been used in development. OpenATV has not yet been verified on a receiver, so installation and playback cannot be guaranteed there.

Service mode 4097 uses the image's streaming player. Modes 5001 and 5002 depend on a working ServiceApp and compatible external players. Available modes and supported audio/video codecs vary by image and receiver.

## Install

Transfer the IPK to the receiver's /tmp directory, then run in an SSH session connected to the receiver:

```sh
opkg install /tmp/StremioPL_0.4.5_all.ipk
```

Restart the Enigma2 graphical interface. Open the plugin menu and start Stremio PL.

## Language and account

Open Settings and select Language / Język to switch between Polish and English. The language is stored on the receiver. Some provider, error and metadata text may remain in its original language.

The plugin reads a personal Real-Debrid token from `/etc/enigma2/stremiopl.token`. Create this file securely on the receiver and restrict permissions with `chmod 600 /etc/enigma2/stremiopl.token`. Never publish or share the token. Select Connect Torrentio RD under Settings and confirm the warning. The token is sent to Torrentio in its HTTPS request URL. Choose Test Real-Debrid connection to verify the account. Disconnect turns off Torrentio RD but retains the token on the receiver.

## Check playback

Under Settings, choose the local MKV and MP4 player test. Try the installed player modes, confirm picture and sound, and use your remote's audio and subtitle controls. A local test cannot establish whether a particular online file or codec will play.

## Troubleshooting

HTTP 429 can indicate a rate limit. Wait before retrying. HTTP 451 is an access refusal reported by the provider for a particular request. A working source on another device does not establish that the requests are identical. Avoid posting tokens, private streaming URLs or account data in logs or issues.

To remove the plugin run `opkg remove enigma2-plugin-extensions-stremiopl`. User configuration files may remain under /etc/enigma2.
