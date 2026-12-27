from __future__ import annotations

from types import SimpleNamespace

import wavelink

from helpers.music.embeds import CONTROLLER_EMBED_TITLE, build_now_playing_embed
from helpers.music.utils import format_duration, format_progress_bar
from helpers.music.views import pause_control_state


class FakeQueue:
    def __init__(self, size: int = 2) -> None:
        self.mode = wavelink.QueueMode.normal
        self._size = size

    def __len__(self) -> int:
        return self._size


def _player(
    *,
    length: int = 180_000,
    position: int = 60_000,
    paused: bool = False,
    current: object | None = ...,
) -> SimpleNamespace:
    if current is ...:
        current = SimpleNamespace(
            title="Song",
            uri="https://example.com/t",
            author="Artist",
            length=length,
            artwork=None,
            extras={"requester_name": "Ada"},
        )
    return SimpleNamespace(
        current=current,
        paused=paused,
        position=position,
        volume=25,
        queue=FakeQueue(),
    )


def test_now_playing_progress_lives_in_description() -> None:
    embed = build_now_playing_embed(_player())  # type: ignore[arg-type]
    description = embed.description or ""
    progress = format_progress_bar(60_000, 180_000)
    assert embed.title == CONTROLLER_EMBED_TITLE
    assert progress in description
    assert f"`{format_duration(60_000)} / {format_duration(180_000)}`" in description
    assert "*Artist*" in description
    assert "Duration" not in {field.name for field in embed.fields}
    assert [field.name for field in embed.fields[:5]] == [
        "Status",
        "Volume",
        "Loop",
        "Requested by",
        "Queue",
    ]
    assert len(embed.fields) == 6


def test_now_playing_live_track_keeps_duration_field() -> None:
    embed = build_now_playing_embed(_player(length=0, position=0))  # type: ignore[arg-type]
    description = embed.description or ""
    assert "▰" not in description
    assert "▱" not in description
    names = [field.name for field in embed.fields]
    assert names == ["Status", "Volume", "Loop", "Requested by", "Queue", "Duration"]
    assert embed.fields[-1].value == "Live"


def test_now_playing_idle() -> None:
    embed = build_now_playing_embed(_player(current=None))  # type: ignore[arg-type]
    assert "Nothing is playing" in (embed.description or "")
    assert [field.name for field in embed.fields] == ["Volume", "Loop", "Up Next"]


def test_pause_control_state() -> None:
    assert pause_control_state(False) == ("⏸️", "Pause")
    assert pause_control_state(True) == ("▶️", "Resume")
