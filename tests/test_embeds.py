from __future__ import annotations

from helpers.embeds import DESCRIPTION_LIMIT, EmbedBuilder, clip


def test_clip_none() -> None:
    assert clip(None, 10) is None


def test_clip_short() -> None:
    assert clip("hello", 10) == "hello"


def test_clip_long() -> None:
    assert clip("abcdefghij", 5) == "abcd…"
    assert len(clip("abcdefghij", 5) or "") == 5


def test_embed_builder_truncates_description() -> None:
    embed = EmbedBuilder(description="x" * (DESCRIPTION_LIMIT + 50)).build()
    assert embed.description is not None
    assert len(embed.description) == DESCRIPTION_LIMIT
    assert embed.description.endswith("…")


def test_embed_builder_fields_and_footer() -> None:
    embed = (
        EmbedBuilder(title="Hello", description="World")
        .add_field("A", "1")
        .add_field("B", "2", inline=False)
        .set_footer("footer")
        .build()
    )
    assert embed.title == "Hello"
    assert embed.description == "World"
    assert len(embed.fields) == 2
    assert embed.fields[1].inline is False
    assert embed.footer.text == "footer"


def test_empty_field_value_uses_placeholder() -> None:
    embed = EmbedBuilder().add_field("name", "").build()
    assert embed.fields[0].value == "\u200b"
