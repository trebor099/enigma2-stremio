# Development tests

Run `sh test.sh` from the repository root. The entry points load earlier regression checks. Tests cover simulated network replies, player navigation, resume points, subtitles, settings, translations and simulated GitHub updates. They do not authenticate with a live account or exercise receiver hardware.

The IPK excludes this directory. Keep both local test clips in StremioPL because the receiver uses them for playback diagnostics. Use synthetic credentials and remove private URLs from reports.
