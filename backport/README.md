# Complete Fire Red Upgrade for Pokémon Diamond

This port runs in US Pokémon Diamond’s ARM9, overlays, field script interpreter and NitroFS. Sinnoh supports all 905 base species through Enamorus and all 766 ordinary attacks in the pinned CFRU release, including the 24 attacks from Legends: Arceus. Use the controls below to play in Sinnoh. The Hisui guide lists the new evolution methods. [Hisui evolutions and forms](hisui/README.md)

## Build and play

Follow the [Diamond installation guide](../INSTALL.md). The enhanced asset tools also use Python 3 with Pillow. In the repository root run:

```sh
make -j8 cfru
```

Open `build/diamond.us.cfru/pokediamond.us.nds` in a Nintendo DS emulator. On Linux, the build uses `tools/bin/wibo` when available. The stock Diamond and Pearl targets have their own build directories. The enhanced ROM loads an existing US Diamond save and initializes the extra storage on first use. Keep a separate copy for the original game. In melonDS, pair the ROM with a copy named `pokediamond.us.sav` in the configured save directory. New species, moves and items use IDs that stock Diamond cannot interpret.

The optional Unbound battle rules also build alongside the standard Diamond port. Run `make -j8 cfru-unbound` and open `build/diamond.us.cfru.unbound/pokediamond.us.nds`. This enables Evaporate, Drill Beak, Grass Dash, Slippery Tail, Portal Power and the freezing Snowball effect in the Sinnoh campaign. If your emulator uses a shared save directory, give each ROM and its corresponding save a distinct basename to keep separate playthroughs.

| Optional ability | Pokémon and slot | Battle effect |
| --- | --- | --- |
| Evaporate | Magcargo, first regular slot (stored byte 114) | Redirects eligible Water moves in doubles and absorbs Water to raise Sp. Atk. On entry or at the end of a turn, ordinary rain clears and Sp. Atk rises one stage. Also prevents Rain Dance and Drizzle without a boost. Utility Umbrella protects the holder from the rain interaction. Primal weather and fixed Circus weather persist. |
| Drill Beak | Spearow and Fearow, hidden slot (196) | Drill Peck, Drill Run and Horn Drill receive guaranteed critical rolls. The usual protections against critical hits apply. |
| Grass Dash | Sunflora, hidden slot (177) | Adds one priority level to a Grass-type move at any HP. |
| Slippery Tail | Seviper, hidden slot (177) | Adds one priority level to Tail Whip, Iron Tail, Tail Glow, Poison Tail, Aqua Tail, Dragon Tail and Tail Slap at any HP. |
| Portal Power | Hoopa Unbound, hidden slot (111) | A non-contact move uses 75% of the attacker’s offensive stat. Long Reach and Protective Pads remove contact for this check. |

The two species switches default to zero. To select them independently, use `make -j8 cfru CFRU_UNBOUND_ABILITIES=1` for the first four or `make -j8 cfru CFRU_PORTAL_POWER=1` for Hoopa. These custom invocations write the standard enhanced output. The named `cfru-unbound` target writes the separate ROM above. Both profiles keep the one-byte save format. A newly generated Pokémon, an Ability Patch or a recalculation of its ability uses the current profile’s slots. Existing saved ability bytes remain readable. Trace, Role Play, Skill Swap and Transform carry the original ability identity in battle.

Fling uses the donor’s item powers. To enable the optional Unbound rule that freezes the target when Snowball is flung, build with `make -j8 cfru CFRU_UNBOUND_SNOWBALL=1`. The default follows the ordinary CFRU Snowball effect.

## Player controls

| Feature | How to use it |
| --- | --- |
| PokéTools | In the field, hold **L** and press **X**. Field Options lets you swap this with the regular X menu, change your outfit or trainer back sprite, toggle HP bars during move animations, display the six base stats on the Pokédex entry page, and set the last healer as a fixed blackout destination. |
| Pokémon Creator | Open **PokéTools → Pokémon Creator** to design and add a Pokémon to your party. [Controls and editable fields](creator/README.md) |
| DexNav | After obtaining the National Pokédex, enter a three-digit National Dex number in PokéTools, then use the Poké Radar in grass. Enter 000 to clear the search. Search levels persist per species. |
| Pokémon Storage | Open the PC from PokéTools or a Pokémon Center. Cycle through 25 boxes of 30 Pokémon each. |
| Pokédex type search | Select one or two types, including Fairy on the second page. Results use the Pokémon’s current base species typing. |
| Inspect Box Pokémon | Choose a Pokémon directly from the storage grid. The field script can read its box, slot, species and level, and lets you select it as a DexNav target. |
| Move Held Item | Open the regular party menu, select a Pokémon holding an item, choose **MOVE ITEM**, then select the recipient. PokéTools also offers this action. If both hold items, the game swaps them. Mail stays in the mailbox system. |
| Level Scaling | In PokéTools, set trainer levels to the highest eligible party level and wild levels to the lowest. Both switches are independent. |
| Wild Double Battles | Enable the option under Field Options. With two healthy Pokémon, ordinary walking encounters on land have a 30% chance to add a second wild opponent from that map. |
| Following Pokémon | The first Pokémon in your party that can battle walks behind you, including inside buildings. Change the party order to switch companions. Face your Pokémon and press **A** to hear its cry and see how it feels. To recall it, hold **L** and press **X**, then choose **Field Options → Following Pokémon → Stay in Poké Ball**. Choose **Walk together** to bring it back. Both new and existing saves start with following enabled. |
| Travel Partner | Recruit Cheryl, Riley, Marley, Buck or Mira in PokéTools. The partner follows you on compatible maps and joins eligible battles. Story partners take priority. |
| Regional Forms | Choose Regional Forms in PokéTools and select a compatible party member. Item-dependent and battle-triggered forms use their own conditions. |
| Trainer appearance | In Field Options, choose Trainer Back Sprite. Select the default, a Sinnoh trainer or partner, or Brendan or May from CFRU. |
| Oreburgh Museum | Bring a Cover, Plume, Jaw or Sail Fossil to the scientist to revive Tirtouga, Archen, Tyrunt or Amaura. If you carry several kinds, select the fossil from his list. |
| Nectars and food | Use a red, yellow, pink or purple Nectar from the Bag to change Oricorio’s style. Big Malasada, Casteliacone, Lumiose Galette, Rage Candy Bar and Shalour Sable cure major status conditions like the Old Gateau. |
| Park Ball and relics | Park Balls guarantee capture and preserve an ordinary wild Pokémon’s original ball. The Mart buys Relic Copper, Silver, Gold, Vase, Band, Statue and Crown. The Crown sells for ₽300,000. |
| Battle gear | Open the Battle Shop in PokéTools for transformation gear, held items, evolution items, Balls, charms, Drives and Memories. Regular Marts also offer stones for eligible species. The Battle Shop sells reusable TM93–TM100. |
| Mega Evolution and Ultra Burst | Equip the matching item, carry the trainer's required gear and hold **L** while choosing a move. Primal Reversion triggers from the corresponding Orb. |
| Z-Moves | Carry a Z-Ring, give the Pokémon its crystal and hold **R** while choosing a compatible move. Signature crystals also check the species, form and base move. |
| Dynamax and Gigantamax | Carry the Dynamax Band and hold **SELECT** while choosing a move. Hold **R + SELECT** to Gigantamax an eligible Pokémon with the Gigantamax factor. Use Max Powder to change the factor. |
| Max Raids | Choose a difficulty in PokéTools. Defeat the boss within ten turns, collect Rare Candy, and choose a Ball to catch it. **Regional Dens** adds six ranks, 999 imported encounters and their individual reward tables. Today’s selection depends on the map. Offer a Wishing Piece to reroll it. |
| Totem Battles | Choose among five bosses in PokéTools. Two healthy party members face the powered-up Totem and its ally in a native double battle. |
| Battle Facility | Choose Singles, Doubles, Inverse, Sky, Battle Sands, Battle Circus or Battle Mine. The facility uses temporary parties and saves a separate streak for each format. Every seventh win awards seven BP. Sands selects moves automatically, Circus changes field conditions, and Mine draws one of ten tiers within four formats, including Little Cup, Ubers, Benjamin Butterfree and Camomons variants. |
| Fusion | Bring both partners and use Fusion in PokéTools. Choose the original pair again with a free party slot to separate them. The partner’s original stats, personality, moves and items are retained. |
| Party-wide experience | Give Exp. Share to any non-Egg party member. Eligible participants receive full base experience, healthy nonparticipants receive half, and eligible party members gain EVs. Remove the last held Exp. Share to turn sharing off. |

## Port coverage

| Area | Implemented in the Diamond build |
| --- | --- |
| Species and Pokédex | The 412 added base species have personal data, level-up moves, cries, battle sprites, shiny palettes, party and box icons, footprints and National Dex records. Diamond's original species IDs stay stable. The later species start at internal ID 502. Another 195 alternate-form records supply distinct personal data and graphics. |
| Damage and types | Fairy typing and badges, updated Steel matchups, modern critical-hit stages and damage, burn, confusion, paralysis, powder immunities, updated species typings, finite weather, four terrains with their own battle backgrounds, type-effectiveness feedback on the move menu and Inverse rules. |
| Moves | The build extends the battle and AI move tables, native effect/subsequence archives, PP, move text, animation lookup, learnsets and reminder compatibility. It updates existing attacks including Hidden Power, Rapid Spin, Growth, Explosion and Leech Life. The 299 ordinary additions and 156 battle-only moves have native animation scripts. Of 386 named presentations, 347 adapt hg-engine DS choreography and 39 reuse Diamond choreography with a palette effect. The port adds 51 particle banks. Hisui species and regional forms learn their original signature moves. Pastoria’s tutor also teaches selected signatures to related Pokémon. Physical and special versions of some transformation moves share a presentation. |
| Trainer decisions | Ordinary trainer battles use a predictive switch and replacement check. It weighs revealed attacks, absorption and immunities, likely KOs, entry hazards, current setup and the other active Pokémon in doubles. |
| Transformations | 48 Mega Evolutions, two Primal forms, Ultra Burst, type and signature Z-Moves, Dynamax, Gigantamax and six Necrozma, Kyurem and Calyrex fusion pairs. Raid bosses use expanded HP, barriers and a turn limit. |
| Abilities and equipment | Hidden slots survive boxing, breeding and evolution. Implemented mechanics include Neutralizing Gas and ability reactivation, Cursed Body, Regenerator, weather and terrain abilities, reactive abilities, RKS System, Eviolite, Assault Vest, Safety Goggles, Protective Pads, Heavy-Duty Boots and Air Balloon. Six Wings award one EV each. Ability Capsule switches eligible regular slots, and Dream Mist grants an eligible hidden slot. Shiny Charm, Oval Charm and Catching Charm work from the Bag. Critical captures use a shorter native animation. The 18 Gems boost their matching move once. Eject Button, Eject Pack and Red Card use the regular switch controller. Roseli, Kee and Maranga Berries can be held, planted, harvested and viewed in the Berry Tag. |
| Breeding and progress | Later-generation egg moves, inherited Balls, hidden abilities, Everstone nature inheritance, Destiny Knot and Power Item IVs, expanded item and level evolutions, reusable TMs, a 50-entry Move Reminder, and modern EV rules. |
| Field and trainer systems | Repel reuse prompt, seasonal outdoor lighting over Diamond's day/night cycle, trainer EVs and class Balls for selected trainers, badge-count obedience, Pickup tables, a nine-digit Coin Case and 600 steps in the Great Marsh. Sinnoh supplies the maps, Battle Tower, partner battles, roaming Pokémon, swarms, Rock Climb and Defog. A trainer sighting turns the player toward an approaching trainer on the same row or column. The field engine adds grass and sand footsteps, an omnidirectional ledge tile (0x7F), and artwork and first-time descriptions on common obtain messages. Field scripts have 12 text buffers of 128 characters. The summary screen wraps around the party or box. Hall of Fame records can display a qualifying Mega or Primal form. |
| Save data | A versioned, checksummed extension stores boxes 19–25, their names and wallpapers, expanded Pokédex progress, radar levels, fusion partners, facility streaks and field preferences in unused pages of the 512 KiB save. The original 18 boxes retain their layout. Version 5 tracks separate streaks for the four Battle Mine formats. It reads stock saves and all four previous extensions, including version 4’s Hisui Pokédex and search progress. The Bag migrates its pockets on load to accommodate the expanded TMs, Berries and Balls. |

### Ability storage

Diamond stores the active ability in one byte. The battle and summary screens resolve the following shared values using the Pokémon's species and form. The same lookup supplies the name in the in-battle ability panel.

| Stored value | Species or form | Displayed ability |
| --- | --- | --- |
| 29 | Solgaleo | Full Metal Body |
| 31 | Regieleki | Transistor |
| 39 | Both Urshifu styles | Unseen Fist |
| 46 | Regidrago | Dragon’s Maw |
| 82 | Galarian Slowbro or Slowking | Quick Draw or Curious Medicine |
| 127 | Calyrex Ice Rider or Shadow Rider | As One, with the corresponding rider description |
| 127 | Other holders | Unnerve |
| 153 | Glastrier or Spectrier | Chilling Neigh or Grim Neigh |
| 153 | Other holders | Moxie |
| 168 | Scorbunny, Raboot or Cinderace | Libero |
| 168 | Other holders | Protean |
| 236 | Neutralizing Gas holders | Neutralizing Gas |
| 226 | Silicobra and Sandaconda | Sand Spit |
| 239 | Arrokuda and Barraskewda | Propeller Tail |
| 239 | Duraludon | Stalwart |
| 242 | Morpeko | Hunger Switch |
| 245 | Galarian Ponyta and Rapidash | Pastel Veil |

## Trainer battle presentation

Local trainer encounters display the opponent's Diamond trainer artwork before the battle. Most trainers use a single portrait. Ace Trainers, Barry, Cyrus and Palmer use the player-versus-opponent sequence. Gym Leaders and League trainers retain their original introductions. Link, partner and multi-trainer encounters use their existing transitions.

Field scripts can place the following instruction immediately before starting a trainer encounter. It applies once. All operands accept constants or field variables.

```asm
.short 0x2DE, 2, 4, 0    @ VS screen, purple background, current opponent
```

Field command `0x2E0` takes one music sequence ID for the next local battle. Zero clears the override. Galactic trainers, commanders and bosses have class music. Thirteen later legendary species use Diamond’s legendary theme. Link battles use their normal track.

The first operand of the mugshot command selects automatic (0), single portrait (1), VS (2) or original transition (3). The second selects automatic (0), green (1), amber (2), orange (3), purple (4) or blue (5). The last selects the opponent's own portrait (0) or a trainer class from `include/constants/trainer_classes.h` plus one.

## Maps and field scripts

The walking Pokémon uses Diamond’s field object and animation system. It returns to its ball while cycling or surfing, during a human partnership, and in areas with their own companion rules, including Amity Square, the Great Marsh and Pal Park. Ordinary single and double wild battles retain their usual party and healing rules.

Diamond renders map geometry in 3D. Map authors can place three independently editable models at one set of ground coordinates using a layer file in `backport/field`. The build compiles each numbered layout into the matching Sinnoh land archive member. Cell 305 includes a worked placement that reproduces its original geometry. Positions, rotations and scales use the native 20.12 format, with 4096 representing one unit. For a new placement, omit `slot` and use a model registered for that map area. Tile behavior, terrain geometry and collision remain separately editable in the land member. [Three-layer map example](field/0305_layers.json)

Script command `0x2E1` customizes one opponent in the next local wild battle. The operands are the enemy party slot (0 or 1), held item, flags and four moves. Use 0xFFFF to preserve an item or move and zero to clear it. Flag 1 requests the hidden ability and flag 2 requests the Gigantamax factor on eligible species. For example, this gives the lead wild Pokémon its hidden ability and Moonblast in its first move slot.

```asm
.short 0x2E1, 0, 0xFFFF, 1, 769, 0xFFFF, 0xFFFF, 0xFFFF
```

Great Marsh script command `0x2DF` takes a counter (0 for Safari Balls or 1 for remaining steps), an operation (0 read, 1 set, 2 add, 3 subtract), an amount and a result variable. An ordinary admission starts with 30 Balls and 600 steps. The field counter accepts up to 65,535 Balls and clamps remaining steps to the configured 600.

## Verification

After compiling, run the checks against the output ROM and matching ELF. These use the real ARM routines under Unicorn and inspect the packed DS archives. The suite needs Pillow, ndspy, Unicorn and the ARM binutils used by the build.

```sh
python3 -m venv /tmp/diamond-cfru-tests
/tmp/diamond-cfru-tests/bin/pip install Pillow ndspy unicorn
/tmp/diamond-cfru-tests/bin/python -m unittest discover -s backport -p 'test*.py'
```

To run the same checks against the optional profile, set `CFRU_VARIANT=unbound` before invoking the test command.

### melonDS playthroughs

* Turtwig followed the player across Twinleaf Town and into a house. After Enamorus moved to the first party slot, it took Turtwig’s place indoors. A shiny Pikachu followed in the Unbound build. The Following Pokémon setting survived a save and cold restart across the two builds.
* A fresh game reached Twinleaf Town and saved. A cold start loaded that version 4 save, the normal Save menu rewrote it as version 5, and a second cold start resumed at the same spot. A separate save retained its Box 25 wallpaper across a restart.
* Roark sent out all three party members, delivered his first-knockout and last-Pokémon lines, and awarded the Coal Badge and TM76. Youngster and Ace Trainer encounters exercised both mugshot styles. Brendan appeared in the battle intro and Ball throw.
* Lucario Mega Evolved, attacked and returned to the field. Battles also exercised All-Out Pummeling, Max Knuckle, Pikachu’s G-Max Volt Crash, Mew’s Genesis Supernova, Alolan Raichu’s Stoked Sparksurfer and Calyrex. Max Powder gave Pikachu its Gigantamax factor.
* Enamorus used Springtide Storm, Kleavor used Stone Axe, and Aegislash changed stance before Shadow Sneak. Zoroark used its disguised name and sprite until a hit revealed it. Mirror Armor reflected Tail Whip, all three ejection items switched battlers, and a Bug Gem was consumed on a knockout. In the optional profile, Magcargo’s Evaporate appeared in battle and blocked Rain Dance. The Intrepid Sword pop-up and Moonblast and Scald animations appeared during battle.
* A cleared raid awarded a Rare Candy, consumed the selected Ball and added the defeated boss to the party. A Regional Den Burmy dropped Net Balls, Berries and Potions before opening the Ball picker. Both opposing sprites appeared in a Totem double battle. The facility ran Sands, Circus and Mine, including a four-Pokémon-per-side Little Cup round at level 5. In a Benjamin Butterfree round, Butterfree used Explosion, devolved into a full-HP Metapod, and used Harden on subsequent turns.
* The Oreburgh scientist listed the fossils in the player's Bag and revived a Sail Fossil into Amaura after the player left and returned. TM100 taught Infestation through the Bag and remained available. The native party menu moved an Exp. Share, party-wide experience awarded the expected gains, and Cheryl followed the player through a Pokémon Center. The wardrobe, all three new Berry Tags, and Pokédex searches and entry badges for Water/Fairy were exercised in-game.

Full-story runs, physical DS hardware and multiplayer compatibility remain unverified.

## Work remaining for upstream parity

* Audit the individual effects and targeting of every added attack, ability, held item and alternate form, plus trainer AI scoring and switching in singles and doubles. A move record or species entry establishes availability. Some special cases still differ in battle.
* Audit the individual move animations, ability pop-ups and form art across the full roster. Mid-battle slides, single-portrait and VS introductions, ten selectable trainer backs and two HP-bar settings are implemented. Several screens and moves use Diamond artwork or choreography.
* Compare Frontier rule combinations, party generation, records and rewards against upstream. The Sinnoh facility currently has seven formats and 3,162 imported competitive sets covering 896 species. [Facility guide](frontier/README.md)
* Finish field and scripting parity, including map-specific movement, follower behavior during scripted events and item presentation outside common obtain scripts. The map authoring format uses Diamond models. Existing FireRed tilesets require conversion. Qualify story, link and original-hardware behavior across saves and modes.

## Source data and credits

The walking sprites use the same pokeemerald-expansion artwork as EmeraldCraft, converted to Diamond’s four-direction field textures. The roster covers all 905 base species through Enamorus. Normal and shiny palettes, alternate forms and female variants have separate resource entries where applicable. The source manifest lists the original sheet or adaptation for every entry. [Sprite manifest](followers/sources.tsv) · [Expansion art and credits](https://github.com/rh-hideout/pokeemerald-expansion/blob/bb1093a7c72d3961d9a37d8e02ad2abc2c866682/CREDITS.md) · [EmeraldCraft follower configuration](https://github.com/bryantleee/emeraldcraft/blob/a76d577a9c45e6efe81f4f433f57760fcc3d7089/include/config/overworld.h)

The rules and move data follow Skeli789's Complete Fire Red Upgrade. Its README describes permitted use, including the requirement for express permission for monetization or optional donations. Species, cries, sprites, forms and evolution data use the companion Dynamic Pokémon Expansion. [CFRU revision and terms](https://github.com/Skeli789/Complete-Fire-Red-Upgrade/tree/b637a27898b14e25dd24d0f69a3e302f0069deb8) · [Dynamic Pokémon Expansion revision and credits](https://github.com/Skeli789/Dynamic-Pokemon-Expansion/tree/cdfc053a56326a13dc5311b24488445e17536b7e)

The added Bag icons, animation choreography and effects use resources from hg-engine. Contemporary move compatibility and Pokédex classifications also draw on PokéAPI data. [hg-engine revision](https://github.com/BluRosie/hg-engine/tree/edbf254b9d54d57d88fe117511144ce2274e86e8) · [hg-engine contributor credits](graphics/HG_ENGINE_CREDITS.md) · [PokéAPI data revision](https://github.com/PokeAPI/pokeapi/tree/de6760be38b60a3024f1d9054330ff265f0dc619)

Diamond’s Pokédex uses 412 footprint records from pokeemerald-expansion. Of these, 303 carry a visible print and the other 109 are blank in the source artwork. [Footprint artwork and project credits](https://github.com/rh-hideout/pokeemerald-expansion/tree/4a6cb621cced5164604468efd84ab07fe3640f7d)

The build reads the checked-in assets and tables. Level-up entries use 16-bit move IDs in 32-bit records, and party and PC Pokémon retain their existing 16-bit move fields. The ordinary move extension starts at 768 and transformation moves start at 1100. Keep assigned numbers stable for existing enhanced saves. The import scripts alongside each catalogue document the input needed to regenerate it.
