#!/usr/bin/env bash
# Run every DESI FEUD suite one after the other; exit non-zero if any fails.
cd "$(dirname "$0")/.." || exit 1
status=0
python3 tests/test_game.py   || status=1
python3 tests/test_layout.py || status=1
python3 tests/test_shuffle.py     || status=1
python3 tests/test_packs.py       || status=1
python3 tests/test_all_packs.py   || status=1
python3 tests/test_skip.py        || status=1
python3 tests/test_player_sound.py || status=1
python3 tests/test_host_sound.py  || status=1
python3 tests/test_reveal.py      || status=1
python3 tests/test_tv.py          || status=1
python3 tests/test_faceoff.py     || status=1
python3 tests/test_reconnect.py   || status=1
python3 tests/test_multiplayer.py || status=1
exit $status
