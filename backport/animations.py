"""Adapt and pack native Nintendo DS move animations into Diamond's two Nitro archives."""
import argparse
import json
import re
import shutil
import struct
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from gimmicks.moves import entries as special_moves
from new_moves import entries as ordinary_moves

BASE = Path(__file__).resolve().parent
DATA = BASE / "animations"
# Each length includes the opcode. Four commands have a variable parameter list.
LENGTH = (2,1,2,1,1,2,2,2,1,1,2,1,3,3,1,1,3,3,3,1,1,1,3,1,6,5,4,1,1,1,1,3,
          2,1,1,1,1,1,1,1,1,1,1,1,2,3,4,5,9,7,1,3,1,2,5,2,1,2,5,1,2,1,3,1,
          4,4,2,1,2,2,6,2,2,9,3,4,3,3,10,9,2,3,4,2,1,2,4,2)
VARIABLE = {45: 2, 54: 4, 55: 1, 78: 9}
COMMANDS = """wait waitstate loop doloop end playse changemonbg resetmonbg cmd08 cmd09 call return cmd0C checkturn
cmd0E cmd0F changebg changebgparam resetbg waitforchangebg2 waitforchangebg cmd15 playsepan cmd17
playsepanmod repeatse waitse cmd1B cmd1C cmd1D cmd1E cmd1F cmd20 cmd21 cmd22 cmd23 cmd24 cmd25 cmd26
cmd27 cmd28 cmd29 cmd2A cmd2B stopse callfunction addparticle addparticle2 addsequentialparticle
addparticlebasedonbattler waitparticle loadparticle cmd34 unloadparticle cmd36 cmd37 initspriteresource
loadspriteresource loadspritemaybe unloadspriteresource resetsprite cmd3D cmd3E cmd3F jumpifside playcry waitcry
cmd43 transform copymonsprite jumpbasedonweather jumpifcontest jumpifplayerattack initresources loadresources
loadpalette loadcell loadcellanm addsomething addsomething2 freeresources enablemonsprite cmd52 cmd53 cmd54
cmd55 cmd56 cmd57""".split()
SOUNDS = {5, 22, 24, 25, 26, 44}
BRANCHES = {10: (1,), 13: (1, 2), 64: (2, 3), 70: (1, 2, 3, 4, 5), 71: (1,), 72: (1,)}


def unpack(blob):
    words = struct.unpack("<%dI" % (len(blob) // 4), blob)
    offset = 0
    commands = []
    while offset < len(words):
        opcode = words[offset]
        count = LENGTH[opcode]
        if opcode in VARIABLE:
            count += words[offset + VARIABLE[opcode]]
        if offset + count > len(words):
            raise ValueError(f"truncated animation command {opcode} at word {offset}")
        commands.append(list(words[offset:offset + count]))
        offset += count
    return commands


def pack(commands):
    words = [value & 0xFFFFFFFF for command in commands for value in command]
    return struct.pack("<%dI" % len(words), *words)


def check(commands):
    words = pack(commands)
    if unpack(words) != list(commands):
        raise ValueError("invalid animation instruction boundaries")
    destinations = set()
    targets = []
    index = 0
    for command in commands:
        destinations.add(index)
        for param in BRANCHES.get(command[0], ()):
            offset = command[param]
            if offset >= 1 << 31:
                offset -= 1 << 32
            targets.append(index + param + offset)
        index += len(command)
    if any(target not in destinations for target in targets):
        raise ValueError("animation branches outside its instruction stream")
    return words


def moves():
    for index, move in ordinary_moves():
        yield index, move["symbol"], move["animation"], move["type"][5:], ""
    for index, (name, kind, category, animation, _, _) in special_moves():
        yield index, re.sub(r"[^A-Z0-9]+", "_", name.upper()).strip("_"), animation, kind, category


def repack(mode, knarc, source, output):
    with TemporaryDirectory(dir=output.parent) as scratch:
        folder = Path(scratch)
        subprocess.run([knarc, "-d", folder, "-u", source], check=True)
        original = sorted(folder.glob("*.bin"))
        prefix = original[0].name.rsplit("_", 1)[0]
        if mode == "particles":
            for particle in sorted((DATA / "particles").glob("*.spa")):
                shutil.copyfile(particle, folder / f"{prefix}_{int(particle.stem):08}.bin")
        else:
            programs = json.loads((DATA / "sequences.json").read_text())
            for index in range(len(original), max(index for index, *_ in moves()) + 1):
                (folder / f"{prefix}_{index:08}.bin").write_bytes(struct.pack("<I", 4))
            for index, name, _, _, _ in moves():
                commands = []
                for line in programs[name]:
                    mnemonic, *values = line.split()
                    commands.append([COMMANDS.index(mnemonic), *(int(v) & 0xFFFFFFFF for v in values)])
                (folder / f"{prefix}_{index:08}.bin").write_bytes(check(commands))
        subprocess.run([knarc, "-d", folder, "-p", output], check=True)


def refresh(hg, armips, hg_sound):
    """Refresh from hg-engine edbf254b9 and its matching pret/pokeheartgold sound constants."""
    hg = hg.resolve()
    source = hg / "armips/move/move_anim"
    stock = BASE.parent / "files/wazaeffect/we"
    stock_ids = {row["name"][5:]: i for i, row in enumerate(json.loads((BASE.parent /
        "files/poketool/waza/waza_tbl.json").read_text())["waza_tbl"])}
    source_ids = {name.replace("_",""): int(number) for name, number in re.findall(
        r"#define MOVE_(\w+)\s+(\d+)", (hg / "include/constants/moves.h").read_text())}
    hg_sounds = {int(n): name for name, n in re.findall(r"#define (SEQ_SE_\w+)\s+(\d+)", hg_sound.read_text())}
    ds_sounds = {name: 1500 + int(n) for name, n in re.findall(
        r"#define (SEQ_SE_\w+)\s+\(SNDARC_SE_BASE \+ (\d+)\)", (BASE.parent / "include/constants/sndseq.h").read_text())}
    # These palettes work with Diamond's screen and battler color blend callbacks.
    colors = dict(zip("NORMAL FIGHTING FLYING POISON GROUND ROCK BUG GHOST STEEL FIRE WATER GRASS ELECTRIC PSYCHIC ICE DRAGON DARK FAIRY".split(),
                      (23254,10975,32558,23667,10617,10578,16142,16398,26420,671,31936,10120,1023,21855,32745,31379,12684,30111)))
    room_background = {"MAGIC_ROOM": 23, "WONDER_ROOM": 28}
    native = {}
    particles = {}
    imported = 0
    (hg / "build/move/move_anim").mkdir(parents=True, exist_ok=True)
    for _, name, animation, kind, category in moves():
        if name in native:
            continue
        source_id = source_ids.get(name.replace("_",""))
        if source_id is None and category:
            source_id = source_ids.get(name.replace("_","") + category)
        original = unpack((stock / f"narc_{stock_ids[animation]:04}.bin").read_bytes())
        script = source / f"{source_id:03}.s" if source_id is not None else None
        if script and script.is_file() and "changepermanentbg" not in script.read_text():
            subprocess.run([armips, script], cwd=hg, check=True, stdout=subprocess.DEVNULL)
            commands = unpack((hg / f"build/move/move_anim/0_{source_id:03}").read_bytes())
            for c in commands:
                if c[0] == 51:
                    asset = c[2]
                    # HeartGold inserts one archive member before Diamond's original move emitters.
                    if asset >= 486:
                        particles[asset] = hg / f"rawdata/move_spa/9_{asset}"
                    if asset >= 32:
                        c[2] -= 1
                if c[0] in SOUNDS:
                    sound = ds_sounds.get(hg_sounds.get(c[1]))
                    if sound is None:
                        sound = next((op[1] for op in original if op[0] in SOUNDS), 1827)
                    c[1] = sound
                if c[0] in (16, 18) and name in room_background:
                    c[1] = room_background[name]
                if c[0] == 85:
                    c[0] = 0  # HG's optional sprite command has no Diamond counterpart.
            imported += 1
        else:
            # CFRU-exclusive moves, persistent terrains, and later Gigantamax presentations
            # use Diamond particle choreography with an attack-type screen flash.
            color = colors[kind]
            commands = [[45, 33, 5, 0, 1, 10, 0, color], [1], *original]
        check(commands)
        native[name] = [" ".join([COMMANDS[c[0]], *(str(v - 2**32 if v >= 2**31 else v) for v in c[1:])]) for c in commands]
    # Compact high IDs so every pointer is a real Nitro archive member.
    mapping = {asset-1: i for i, asset in enumerate(sorted(particles), 485)}
    for name, program in native.items():
        for i,line in enumerate(program):
            cmd, *args = line.split()
            if cmd == "loadparticle" and int(args[1]) in mapping:
                program[i] = f"{cmd} {args[0]} {mapping[int(args[1])]}"
    for slot, path in particles.items():
        (DATA / "particles" / f"{mapping[slot-1]:04}.spa").write_bytes(path.read_bytes())
    (DATA / "sequences.json").write_text("{\n" + ",\n".join(
        "  " + json.dumps(name) + ": " + json.dumps(lines) for name, lines in native.items()) + "\n}\n")
    print(f"{len(native)} native presentations, {imported} adapted HG Engine scripts, {len(particles)} expanded particle banks")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("particles", "moves", "refresh"))
    parser.add_argument("args", nargs=3)
    args = parser.parse_args()
    if args.mode == "refresh":
        refresh(Path(args.args[0]), Path(args.args[1]).resolve(), Path(args.args[2]))
    else:
        repack(args.mode, args.args[0], Path(args.args[1]), Path(args.args[2]))
