"""Pack the DS item icons, or refresh them from hg-engine's indexed 32×32 artwork."""
import re
import struct
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo

HERE = Path(__file__).resolve().parent
ART = HERE / "graphics/item_icons.zip"


def refresh(source):
    from PIL import Image
    base = HERE.parent / "files/itemtool/itemdata/item_icon"
    cg_header = (base / "narc_0480.NCGR").read_bytes()[:48]
    pal_header = (base / "narc_0481.NCLR").read_bytes()[:40]
    with ZipFile(ART, "w") as out:
        for catalog in [HERE / "mega/items.inc", HERE / "battle_items.inc"]:
            for symbol, idx in re.findall(r'ITEM\((\w+), (\d+),', catalog.read_text()):
                name = symbol.lower() + ("_bag" if symbol.endswith("_Z") else "")
                if symbol == "LINK_STONE": name = "linking_cord"
                if symbol.endswith("_WING"): name = name[:-4] + "feather"
                if symbol == "MAX_POWDER": name = "quick_powder"
                if symbol == "DREAM_MIST": name = "ability_patch"
                if symbol == "HISUI_ROCK": name = "grit_rock"
                with Image.open(source / (name + ".png")) as im:
                    if im.mode != "P" or im.size != (32, 32) or im.getextrema()[1] > 15:
                        raise ValueError(symbol)
                    indices = im.load()
                    tiles = bytes(indices[x+i,y+j] | indices[x+i+1,y+j] << 4
                                  for y in range(0,32,8) for x in range(0,32,8)
                                  for j in range(8) for i in range(0,8,2))
                    rgb = (im.getpalette() + [0]*768)[:48]
                    colors = [sum((rgb[i+k] >> 3) << (5*k) for k in range(3)) for i in range(0,48,3)]
                first = 703 + (int(idx) - 465) * 2
                for member, data in ((first, cg_header + tiles),
                                     (first+1, pal_header + struct.pack("<16H", *colors) + bytes(480))):
                    out.writestr(ZipInfo(f"item_icon_{member:08}.bin"), data, ZIP_DEFLATED)


def pack(knarc, base, output):
    with TemporaryDirectory(dir=output.parent) as work:
        subprocess.run([knarc, "-d", work, "-u", base], check=True)
        with ZipFile(ART) as data:
            data.extractall(work)
        subprocess.run([knarc, "-d", work, "-p", output], check=True)


if __name__ == "__main__":
    if sys.argv[1] == "--refresh":
        refresh(Path(sys.argv[2]))
    else:
        pack(sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]))
