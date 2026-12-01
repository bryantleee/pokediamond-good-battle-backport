"""Append both battle facings and palettes for each imported form to otherpoke.narc."""
import io
import struct
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from PIL import Image


def characters(sprite, header):
    if sprite.mode != "P" or sprite.getextrema()[1] > 15:
        raise ValueError("Expected an indexed four-bit battle sprite")
    if sprite.size == (160, 80):
        canvas = sprite
        # Diamond treats the final four pixels as its backwards cipher seed.
        # These HG back sprites extend to the bottom edge; use the empty top row.
        if any(sprite.tobytes()[-4:]):
            if sprite.crop((0,0,160,1)).getbbox(): raise ValueError("Sprite has no empty margin")
            canvas = Image.new("P",(160,80))
            canvas.paste(sprite,(0,-1))
    elif sprite.size == (64, 64):
        canvas = Image.new("P", (160, 80))
        for x in (8, 88):
            canvas.paste(sprite, (x, 12))
    else:
        raise ValueError(f"Unsupported battle sprite dimensions {sprite.size}")
    pixels = canvas.tobytes()
    packed = bytes(a | (b << 4) for a, b in zip(pixels[::2], pixels[1::2]))
    words = list(struct.unpack("<3200H", packed))
    assert words[-1] == 0
    # Diamond decrypts backwards, taking its initial key from the last halfword.
    key = 0xA5B3
    for index in reversed(range(len(words))):
        words[index] ^= key & 0xFFFF
        key = (key * 0x41C64E6D + 0x6073) & 0xFFFFFFFF
    return header + struct.pack("<3200H", *words)


def palette(sprite, header):
    colors = sprite.getpalette()[:48]
    colors += [0] * (48 - len(colors))
    values = [(r >> 3) | ((g >> 3) << 5) | ((b >> 3) << 10) for r, g, b in zip(colors[::3], colors[1::3], colors[2::3])]
    return header + struct.pack("<16H", *values)


def build(knarc, base, output):
    with TemporaryDirectory(dir=output.parent) as scratch, ZipFile(Path(__file__).with_name("sprites.zip")) as archive:
        root = Path(scratch)
        subprocess.run([knarc, "-d", root, "-u", base], check=True)
        assert len(list(root.glob("*.bin"))) == 213
        char_header = (root / "otherpoke_00000000.bin").read_bytes()[:48]
        pal_header = (root / "otherpoke_00000212.bin").read_bytes()[:40]
        for i in range(len(archive.namelist()) // 2):
            front, back = [Image.open(io.BytesIO(archive.read(f"{i:02}_{facing}.png"))) for facing in ("front", "back")]
            data = (characters(back, char_header), characters(front, char_header), palette(front, pal_header), palette(back, pal_header))
            for j, member in enumerate(data):
                (root / f"otherpoke_{213 + 4*i + j:08d}.bin").write_bytes(member)
        subprocess.run([knarc, "-d", root, "-p", output], check=True)


if __name__ == "__main__":
    build(sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]))
