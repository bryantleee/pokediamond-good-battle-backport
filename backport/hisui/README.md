# Hisui in Diamond

Diamond includes Wyrdeer, Kleavor, Ursaluna, Basculegion, Sneasler, Overqwil and Enamorus at National Pokédex numbers 899–905. Hisuian regional variants, White-Striped Basculin, female Basculegion, Therian Enamorus and the Origin Formes of Dialga and Palkia have their own personal data, level-up moves, battle sprites and party icons. The seven new species also have individual cries. These additions make all 82 Hisui entries in CFRU’s competitive roster playable.

## Evolving a party member

| Pokémon | Method in Diamond |
| --- | --- |
| Stantler → Wyrdeer | Land Psyshield Bash 20 times, then level up. |
| Hisuian Qwilfish → Overqwil | Land Barb Barrage 20 times, then level up. |
| White-Striped Basculin → Basculegion | Accumulate 294 HP of recoil damage without fainting, then level up. Its gender determines its form. |
| Scyther → Kleavor | Use Black Augurite. |
| Ursaring → Ursaluna | Use a Peat Block at night. |
| Hisuian Sneasel → Sneasler | Level up during the day while holding a Razor Claw. |
| Hisuian Growlithe → Hisuian Arcanine | Use a Fire Stone. |
| Hisuian Voltorb → Hisuian Electrode | Use a Leaf Stone. |
| Hisuian Zorua → Hisuian Zoroark | Reach level 30. |
| Hisuian Sliggoo → Hisuian Goodra | Reach at least level 50 in rain or fog. |
| Quilava, Dewott, Petilil, Rufflet, Goomy, Bergmite or Dartrix → Hisuian evolution | Use a Hisui Rock. |

The three new evolution items are available in the PokéTools Battle Shop and as regional Raid Den rewards. Move and recoil counters stay with the individual Pokémon through saving and PC storage. The Pokémon Forms menu also gives access to the selectable regional and Origin forms. Sharpness on Kleavor or Hisuian Samurott increases the power of slicing moves by 50%.

## Regenerating the data

The offline build uses the checked-in records. After refreshing the earlier DPE species and form tables, refresh the Hisui entries from matching source checkouts. Run these commands from the repository root.

```sh
PYTHONPATH=backport python3 backport/species/hisui_moves.py /path/to/pokeapi/data/v2/csv
python3 backport/hisui/import_roster.py /path/to/hg-engine /path/to/pokeapi/data/v2/csv/pokemon_species.csv
python3 backport/frontier/import_spreads.py /path/to/Complete-Fire-Red-Upgrade
```

Stats, abilities, sprite sheets, icons and cries use hg-engine artwork and data. The importer maps the species’ official names and Pokédex metadata from PokéAPI. The learnset generator uses Legends: Arceus level-up and training-ground moves, plus compatible breeding and machine moves from Scarlet and Violet. [hg-engine revision and contributors](https://github.com/BluRosie/hg-engine/tree/edbf254b9d54d57d88fe117511144ce2274e86e8) · [PokéAPI dataset](https://github.com/PokeAPI/pokeapi/tree/de6760be/data/v2/csv) · [CFRU Frontier roster](https://github.com/Skeli789/Complete-Fire-Red-Upgrade/blob/b637a27898b14e25dd24d0f69a3e302f0069deb8/src/Tables/battle_tower_spreads.h)
