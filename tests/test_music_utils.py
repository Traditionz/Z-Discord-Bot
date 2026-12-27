from __future__ import annotations

from types import SimpleNamespace

import wavelink

from helpers.music.utils import (
    clamp_volume_percent,
    format_duration,
    format_progress_bar,
    lavalink_is_ready,
    loop_mode_label,
    track_display,
    track_end_action,
    track_requester,
)


def test_format_duration_live() -> None:
    assert format_duration(None) == "Live"
    assert format_duration(-1) == "Live"


def test_format_duration_minutes() -> None:
    assert format_duration(0) == "0:00"
    assert format_duration(65_000) == "1:05"


def test_format_duration_hours() -> None:
    assert format_duration(3_661_000) == "1:01:01"


def test_progress_bar_bounds() -> None:
    assert format_progress_bar(0, 0) == ""
    bar = format_progress_bar(50, 100, width=10)
    assert len(bar) == 10
    assert bar == "▰" * 5 + "▱" * 5


def test_clamp_volume() -> None:
    assert clamp_volume_percent(-5, maximum=75) == 0
    assert clamp_volume_percent(200, maximum=75) == 75
    assert clamp_volume_percent(40, maximum=75) == 40


def test_loop_mode_labels() -> None:
    assert "Normal" in loop_mode_label(wavelink.QueueMode.normal)
    assert "Track" in loop_mode_label(wavelink.QueueMode.loop)
    assert "Queue" in loop_mode_label(wavelink.QueueMode.loop_all)


def test_track_end_skip_does_not_auto_advance() -> None:
    assert track_end_action("stopped", connected=True, queue_empty=False, playing=False) == "ignore"
    assert track_end_action("replaced", connected=True, queue_empty=False, playing=True) == "ignore"


def test_track_end_last_skip_deletes_controller() -> None:
    assert track_end_action("stopped", connected=True, queue_empty=True, playing=False) == "delete"


def test_track_end_finished_advances() -> None:
    assert (
        track_end_action("finished", connected=True, queue_empty=False, playing=False) == "advance"
    )
    assert (
        track_end_action("loadFailed", connected=True, queue_empty=False, playing=False)
        == "advance"
    )


def test_track_end_cleanup_or_disconnect_deletes() -> None:
    assert track_end_action("cleanup", connected=True, queue_empty=False, playing=True) == "delete"
    assert (
        track_end_action("finished", connected=False, queue_empty=False, playing=False) == "delete"
    )


def test_track_display_strips_brackets() -> None:
    track = SimpleNamespace(title="Song [Live]", uri="https://example.com/x", author="A")
    rendered = track_display(track)  # type: ignore[arg-type]
    assert "(Live)" in rendered
    assert "https://example.com/x" in rendered


def test_track_requester_from_extras() -> None:
    track = SimpleNamespace(extras={"requester_name": "Ada", "requester_id": 1})
    assert track_requester(track) == "Ada"  # type: ignore[arg-type]
    track = SimpleNamespace(extras={"requester_id": 99})
    assert track_requester(track) == "<@99>"  # type: ignore[arg-type]
    track = SimpleNamespace(extras=None)
    assert track_requester(track) == "Unknown"  # type: ignore[arg-type]


def test_lavalink_is_not_ready_without_nodes() -> None:
    assert lavalink_is_ready() is False
