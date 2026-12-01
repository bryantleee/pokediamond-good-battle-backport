"""Convert CFRU's four trainer poses to Diamond's static pair and throwing sequence."""
import sys
from pathlib import Path

from PIL import Image
from mega.graphics import characters, palette

SHAPES = ((0, 0, 64, 64), (64, 0, 16, 32), (64, 32, 16, 32),
          (0, 64, 32, 16), (32, 64, 32, 16), (64, 64, 16, 16))


def throw_tiles(frame):
    # The six objects in Lucas's 80x80 cell use 1D tile addressing.
    canvas = Image.new("P", (80, 80))
    canvas.paste(frame, (8, 16))
    pixels = canvas.load()
    data = bytearray()
    for left, top, width, height in SHAPES:
        for y in range(top, top + height, 8):
            for x in range(left, left + width, 8):
                for row in range(y, y + 8):
                    for col in range(x, x + 8, 2):
                        data.append(pixels[col, row] | (pixels[col + 1, row] << 4))
    return data


def build(folder, out):
    obj = Path("files/battle/graphic/batt_obj")
    back = Path("files/poketool/trgra/trbgra")
    for i, trainer in enumerate(("Brendan", "May")):
        source = Image.open(folder / f"gTrainerBackPic_{trainer}.png")
        if source.mode != "P" or source.size != (64, 256) or max(source.getdata()) > 15:
            raise ValueError(f"Expected four 16-color poses for {trainer}")
        frames = [source.crop((0, y, 64, y + 64)) for y in range(0, 256, 64)]
        name = lambda member: out / f"{member:04d}_{trainer}.bin"
        name(16 + 2*i).write_bytes(characters(frames[0], (back / "narc_0000.NCGR").read_bytes()[:48]))
        name(17 + 2*i).write_bytes(palette(source, (back / "narc_0000.NCLR").read_bytes()[:40]))
        # DS animation timing has five cells. Hold the ready pose for the first two.
        throw = b"".join(throw_tiles(frames[n]) for n in (0, 0, 1, 2, 3))
        (out / f"{280+i:04d}_{trainer}.NCGR").write_bytes((obj / "narc_0195.NCGR").read_bytes()[:48] + throw)
        template = (obj / "narc_0047.NCLR").read_bytes()
        name(282+i).write_bytes(palette(source, template[:40]) + template[72:])


if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]))
