# Battle Frontier challenges

Open PokéTools with **L + X**, then choose **Battle Facility**. Diamond uses temporary teams and records a separate streak for each challenge, including each of the four Mine formats. The other six challenges run at level 50. A win awards one Battle Point, with seven points on every seventh win.

| Challenge | Rules |
| --- | --- |
| Singles and Doubles | Bring up to three or four Pokémon respectively. Opposing leads rotate between a Mega stone, a Z Crystal and Gigantamax. |
| Inverse | Super-effective attacks become resisted. Resistances and immunities become weaknesses. |
| Sky | Flying Pokémon and eligible Levitate users participate. |
| Battle Sands | Battle commands and forced replacement selections run automatically. On the player side, the controller scores available attacks using power, accuracy, STAB and the target's types. Diamond runs the opponent's trainer AI. |
| Battle Circus | Each battle announces its random field conditions. The 32 conditions include terrains, weather, rooms, inverse matchups, side conditions and personal effects. Higher streaks can combine up to five compatible effects. |
| Battle Mine | Choose one of four formats with ten possible tiers. Each round shows its tier, level, team size, single or double format and battle conditions before you enter. |

## Entering the Battle Mine

Bring six Pokémon. Each one must qualify for every tier in the chosen group under both singles and doubles restrictions. Admission checks species, regional form, ability, held item and all four moves. Eggs cannot enter. When a member is ineligible, the receptionist identifies its party slot. Earlier enhanced saves keep the former Mine streak under the first format.

| Mine format | Possible tiers |
| --- | --- |
| OU / Camomons / BB | OU uses its singles or doubles ban list. Camomons takes typing from the first two moves. Under Benjamin Butterfree rules, a fainted evolved Pokémon can return as its immediately preceding evolution with full HP, cleared status and reset stat stages. Its moves must be legal for the preceding stage. A first-stage Pokémon faints normally. |
| Scaled Stats | Scalemons scales the five non-HP base stats toward a total of 600 and caps each at 255. The 350 Cup doubles the base stats of species with a total of 350 or less. Average Mons sets all base stats to 100. Shedinja retains 1 HP. |
| Little Cup | Little Cup or Little Cup Camomons, always at level 5. Entrants come from the upstream Little Cup eligibility list. |
| Ubers | Ubers or Ubers Camomons. Legendary and designated competitive sets enter the draw. The donor bans Zacian, Moody and its universal evasion and one-hit KO moves. |

Early rounds use three Pokémon per side in singles and four in doubles. Larger streaks can draw teams of one to six, with at least two per side in doubles. Outside Little Cup, levels begin at 50. Streaks 10–18 choose 50 or 100, streak 19 uses 50, and streak 49 uses 100. Other rounds from streak 20 can choose any level from 1 to 100 and can independently enable inverse matchups or Dynamax. At streak 45 and above, there is a 10% chance of a rental singles battle with generated teams on both sides.


The opponents draw from 3,162 legal sets covering 896 species. The roster includes 261 alternate-form sets and 47 sets holding type Gems. The pool progresses through Little Cup, Middle Cup and general Frontier sets. Legendary sets become possible from a streak of 21. Opponents can use regional, appliance, fused and other alternate forms. The importer carries over the species, form, held item, four moves, IVs, EVs, nature, ability slot, Gigantamax factor and singles/doubles eligibility. The donor contains 3,195 rows. Diamond imports all 82 sets that rely on the extended Hisui roster. The remaining 33 donor rows comprise 23 empty placeholders and ten spreads over the EV limits.

Diamond reads each 28-byte record from member 850 of the trainer data NARC. Stock trainer indexes 0 through 849 keep their original data. To regenerate the binary and tier index, run the following from the repository root with a local copy of the pinned donor.

```sh
python3 backport/frontier/import_spreads.py /path/to/Complete-Fire-Red-Upgrade
python3 backport/frontier/import_mine.py /path/to/Complete-Fire-Red-Upgrade
python3 backport/frontier/benjamin.py /path/to/Dynamic-Pokemon-Expansion /path/to/Complete-Fire-Red-Upgrade
```

The checked-in roster comes from the donor’s optional Pokémon Unbound table. In the standard Diamond port, its ability slots use the pinned Dynamic Pokémon Expansion roster. The separate `make cfru-unbound` build uses the donor’s optional abilities for the corresponding rental and enemy sets and for the same species in Sinnoh. Magcargo has Evaporate in its first slot. Spearow and Fearow have hidden Drill Beak, Sunflora has hidden Grass Dash, Seviper has hidden Slippery Tail, and Hoopa Unbound has hidden Portal Power. [Frontier source and rules](https://github.com/Skeli789/Complete-Fire-Red-Upgrade/blob/b637a27898b14e25dd24d0f69a3e302f0069deb8/src/frontier.c) · [Upstream roster and credits](https://github.com/Skeli789/Complete-Fire-Red-Upgrade/blob/b637a27898b14e25dd24d0f69a3e302f0069deb8/src/Tables/battle_tower_spreads.h)
