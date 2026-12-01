# Pokémon Diamond

[![build](https://github.com/pret/pokediamond/actions/workflows/build.yml/badge.svg?branch=master)](https://github.com/pret/pokediamond/actions/workflows/build.yml)

This is a WIP decompilation of Pokémon Diamond.

This fork builds a playable US Diamond with a native port of features from Complete Fire Red Upgrade, including 905 base species, an expanded battle engine and 25 PC boxes. Your lead Pokémon can follow you through Sinnoh using overworld artwork from pokeemerald-expansion. Build it with `make -j8 cfru`, then open `build/diamond.us.cfru/pokediamond.us.nds` in a DS emulator. A second target, `make -j8 cfru-unbound`, enables the donor’s optional ability and Snowball rules in Sinnoh. The player guide covers controls, verification and remaining gaps. [Backport guide](backport/README.md)

It builds the following ROMs:

* [**pokediamond.us.nds**](https://datomatic.no-intro.org/index.php?page=show_record&s=28&n=1015) `sha1: a46233d8b79a69ea87aa295a0efad5237d02841e`
* [**pokepearl.us.nds**](https://datomatic.no-intro.org/index.php?page=show_record&s=28&n=1016) `sha1: 99083bf15ec7c6b81b4ba241ee10abd9e80999ac`

To set up the repository, see [INSTALL.md](INSTALL.md).

For contributor instructions, see [CONTRIBUTING.md](CONTRIBUTING.md).

For contacts and other pret projects, see [pret.github.io](https://pret.github.io/).
