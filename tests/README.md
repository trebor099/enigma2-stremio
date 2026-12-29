# Development tests

Run `sh test.sh` from the repository root. This checks current PL/EN documentation and installer versions, modern regression suites, both current package checksums and their packaged sources. CI additionally runs the Legacy package under Python 2.7.18. All tests use simulated Enigma2 components and synthetic credentials; physical receiver testing remains necessary.

The historical regression files are retained. The standalone `tests/test60.py` additionally checks the detailed web panel behavior; its external OpenWebif hook bytecode cleanup assertion is currently failing in the 0.8.0 build. This known packaging regression is separate from the release checks and must be fixed in a subsequent version (do not replace already published 0.8.0 packages). The test remains available so the regression can be reproduced.

Keep both local test clips in StremioPL; the receiver uses them for playback diagnostics. Never include account tokens, private URLs or unredacted logs in reports.
