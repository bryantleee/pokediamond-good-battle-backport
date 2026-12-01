"""Import 16×16 Pokédex footprints from rh-hideout/pokeemerald-expansion."""
from pathlib import Path
import sys

from PIL import Image

from data import catalog


def import_footprints(project):
    data = bytearray()
    for species in catalog():
        directory = project / "graphics/pokemon" / species["symbol"].lower()
        source, = directory.rglob("footprint.png")
        with Image.open(source) as image:
            if image.size != (16, 16) or image.getextrema() not in ((0, 0), (0, 1)):
                raise ValueError(f"Unexpected footprint format in {source}")
            for y in range(16):
                for x in (0, 8):
                    data.append(sum(image.getpixel((x + bit, y)) << bit for bit in range(8)))
    Path(__file__).with_suffix(".bin").write_bytes(data)


if __name__ == "__main__":
    import_footprints(Path(sys.argv[1]))
