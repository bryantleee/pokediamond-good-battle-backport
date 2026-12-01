# Battle forms and transformation gear

Obtain a Key Stone, Z-Ring, Dynamax Band and the required held items from the Battle Shop in PokéTools. Open PokéTools in the field with **L + X**. Ordinary Marts also offer Mega Stones for eligible party members.

| In the Fight menu | Result |
| --- | --- |
| Hold **L** and choose a move | Mega Evolve an eligible Pokémon with its matching stone. Rayquaza needs Dragon Ascent. A fused Necrozma with Ultranecrozium Z and a trainer Z-Ring can Ultra Burst. |
| Hold **R** and choose a compatible move | Use the held crystal’s type-specific or signature Z-Move. |
| Hold **SELECT** and choose a move | Dynamax for three turns. Attacks become Max Moves and status moves become Max Guard. |
| Hold **R + SELECT** and choose a move | Gigantamax a Pokémon with an eligible form and the Gigantamax factor. Its matching type of attack becomes its G-Max Move. |

Groudon and Kyogre undergo Primal Reversion when they enter with the Red Orb or Blue Orb. Mega Evolution, offensive Z-Power and Dynamax each have their own once-per-trainer use in single-player battles. Battle-only forms live in the battle context. The captured raid boss keeps its personality, normal HP and persistent form. A boss caught after Gigantamaxing keeps the Gigantamax factor. Max Powder in the Battle Shop gives or removes the factor on eligible party members. Ordinary encounters, gifts and Pokémon from earlier saves start without it. Eggs do not inherit it.

The port includes 48 Mega Evolutions, both Primal forms, 34 Gigantamax forms, 17 signature Z-Moves and 18 standard Z/Max types. Diamond also displays both fused forms each for Kyurem, Necrozma and Calyrex, Ultra Necrozma, the busted Mimikyu and Silvally's Memory forms. Generic Dynamax uses a scaled and tinted sprite. Many attacks use an existing Diamond animation.

The **Pokémon Forms** option in PokéTools selects regional forms, capped Pikachu, Rotom appliances, Urshifu styles and other persistent variants. Eggs, gender, held items, evolution and battle abilities control additional forms. Galarian Slowpoke evolves with a Galarica Cuff or Wreath. Giratina uses the Griseous Orb, Fairy Arceus uses a Pixie Plate and the two crowned wolves use their respective Rusted item. Fusion in PokéTools stores the complete partner until you split the pair. The PC, link-trade and GTS checks protect an active host when it would leave the save.

The port adds 195 form-specific personal records, learnsets and party icons. Across all battle and persistent transformations, it adds 306 sets of front and back graphics with normal and shiny palettes. Aegislash, Darmanitan, Wishiwashi, Zygarde, Minior, Greninja, Meloetta, Cramorant, Eiscue and Morpeko can change form during battle. Xerneas displays neutral colors in the party and active colors in battle. Hisui’s seven additional species, regional variants and Origin forms use data from hg-engine and PokéAPI, including their original Legends: Arceus learnsets.

The checked-in indexed sprite sources and gameplay tables support offline builds. To update them from local checkouts of the pinned upstream revisions, run the following in the project root.

```sh
python3 backport/mega/import_forms.py /path/to/Dynamic-Pokemon-Expansion /path/to/Complete-Fire-Red-Upgrade
python3 backport/gimmicks/import_power.py /path/to/Complete-Fire-Red-Upgrade
```

The sprite builder encodes front and back graphics in Diamond's encrypted 4bpp format and appends normal and shiny palettes to the original form archive. Most artwork and palettes are from Dynamic Pokémon Expansion. The Hisui additions use hg-engine. [Hisui evolutions and data regeneration](../hisui/README.md) [Sprite contributors and terms](https://github.com/Skeli789/Dynamic-Pokemon-Expansion/tree/cdfc053a56326a13dc5311b24488445e17536b7e) · [CFRU battle data and credits](https://github.com/Skeli789/Complete-Fire-Red-Upgrade/tree/b637a27898b14e25dd24d0f69a3e302f0069deb8)
