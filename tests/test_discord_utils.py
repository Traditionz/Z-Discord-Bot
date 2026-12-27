from __future__ import annotations

from helpers.discord_utils import safe_filename


def test_safe_filename_strips_paths() -> None:
    assert ".." not in safe_filename("../../etc/passwd")
    assert "/" not in safe_filename("a/b/c.txt")
    assert safe_filename("song name.mp3").endswith(".mp3")


def test_safe_filename_fallback() -> None:
    assert safe_filename("???", fallback="file") == "file"
