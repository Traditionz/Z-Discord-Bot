from __future__ import annotations

from cogs.pokemon import matches_pokemon_guess, normalize_guess


def test_normalize_collapses_whitespace() -> None:
    assert normalize_guess("  Mr   Mime  ") == "mr mime"


def test_matches_full_and_base_name() -> None:
    assert matches_pokemon_guess("porygon-z", "porygon-z")
    assert matches_pokemon_guess("porygon z", "porygon-z")
    assert matches_pokemon_guess("PorygonZ", "porygon-z")
    assert matches_pokemon_guess("charmander", "charmander")
    assert matches_pokemon_guess("CHARMANDER", "charmander")


def test_rejects_wrong_guess() -> None:
    assert not matches_pokemon_guess("pikachu", "charmander")
    assert not matches_pokemon_guess("", "charmander")
    assert not matches_pokemon_guess("   ", "charmander")
