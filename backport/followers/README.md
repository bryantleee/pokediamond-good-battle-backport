# Following Pokémon artwork

Diamond's field renderer uses the Pikachu model’s 32 × 32 texture cells. Each of the 905 species has its own walk cycle. The archive also covers regional forms, fusions, Unown letters, weather and plate forms, Mega Evolutions, Primal Reversions, Gigantamax appearances and 97 female sprite overrides. A normal and shiny palette accompany each of the 1,364 lookups.

The source expansion provides six- and eight-pose sheets. The converter preserves distinct east-facing artwork on asymmetric species, mirrors west-facing poses where the source does, and fits the largest species into the field model’s native cell. The separate sprite table in hg-engine supplies 97 additional sheets, including Alcremie sweets, Silvally Memories and capped Pikachu. Four juvenile regional evolution variants share their species’ normal walking art, matching DPE’s assignments.

Surfing Pikachu and Flying Pikachu use the original Pikachu walk poses with DPE’s surfboard or balloons. Zygarde Cell and Core use DPE front and back artwork and their own shiny palettes, with a two-frame vertical bob and mirrored side views. The source manifest identifies each contribution. [Per-variant asset manifest](sources.tsv)

## Build and regeneration

The normal offline build reads `walk_cycles.zip`. It preserves the existing 414 members of `data/mmodel/mmodel.narc`. Normal and shiny members follow in pairs, starting at member 414. The runtime looks up an internal species ID, form and female override in `forms.inc`. The first 905 variant indices follow National Pokédex order.

To regenerate the source archive, install Pillow and provide local checkouts of the pinned repositories. The importer verifies that the relevant artwork matches the specified revisions.

```sh
python3 backport/followers/import_art.py /path/to/pokeemerald-expansion /path/to/hg-engine
```

Directional artwork and palettes come from the contributors to pokeemerald-expansion 1.17.1, hg-engine and Dynamic Pokémon Expansion. Diamond's Pikachu texture dictionary and animation layout come from the user's original game. [Expansion source and credits](https://github.com/rh-hideout/pokeemerald-expansion/blob/bb1093a7c72d3961d9a37d8e02ad2abc2c866682/CREDITS.md) · [hg-engine source](https://github.com/BluRosie/hg-engine/tree/edbf254b9d54d57d88fe117511144ce2274e86e8) · [hg-engine artists](../graphics/HG_ENGINE_CREDITS.md) · [DPE artwork and credits](https://github.com/Skeli789/Dynamic-Pokemon-Expansion/tree/cdfc053a56326a13dc5311b24488445e17536b7e)
