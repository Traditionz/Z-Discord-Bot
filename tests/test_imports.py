from __future__ import annotations

import importlib


def test_cogs_and_helpers_import() -> None:
    for module in (
        "cogs.currency",
        "cogs.fun",
        "cogs.members",
        "cogs.music",
        "cogs.pokemon",
        "cogs.simple_examples",
        "cogs.utils",
        "helpers.embeds",
        "helpers.command_errors",
        "helpers.discord_utils",
        "helpers.types",
        "helpers.music.utils",
        "helpers.music.embeds",
        "helpers.music.player",
        "helpers.music.views",
        "database.connection",
        "services.currency_service",
        "config",
    ):
        importlib.import_module(module)
