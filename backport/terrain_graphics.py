"""Pack CFRU terrain artwork into tile-ordered runs for Diamond's main battle BG."""
import itertools
import struct
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image


def image_data(path):
    with Image.open(path) as source:
        # The second landscape in each upstream sheet omits the FireRed platforms.
        # Diamond supplies the platforms for the current encounter separately.
        field = source.crop((0, 240, 256, 368)).resize((256, 256), Image.Resampling.NEAREST)
        palette = source.getpalette()
    pixels = field.tobytes()
    colors = bytes(pixels[(y + dy) * 256 + x + dx] for y in range(0, 256, 8)
                   for x in range(0, 256, 8) for dy in range(8) for dx in range(8))
    result = bytearray()
    for i in range(16):
        r, g, b = (v >> 3 for v in palette[3*i:3*i+3])
        result.extend(struct.pack("<H", r | (g << 5) | (b << 10)))
    for color, run in itertools.groupby(colors):
        assert color < 16
        count = sum(1 for _ in run)
        while count:
            size = min(256, count)
            result.extend((size - 1, color + 16))
            count -= size
    return result


def repack(knarc, base, output):
    assets = Path(__file__).parent / "graphics/terrain"
    with TemporaryDirectory(dir=output.parent) as scratch:
        directory = Path(scratch)
        subprocess.run([knarc, "-d", directory, "-u", base], check=True)
        assert len(list(directory.glob("*.bin"))) == 257
        for number, kind in enumerate(("Electric", "Grassy", "Misty", "Psychic"), start=257):
            (directory / f"batt_bg_{number:08}.bin").write_bytes(image_data(assets/f"BG_{kind}_Terrain.png"))
        subprocess.run([knarc, "-d", directory, "-p", output], check=True)


if __name__ == "__main__":
    repack(sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]))
