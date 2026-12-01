"""Tint Diamond's single-portrait streak background to match its versus transitions."""
import colorsys
import struct
import sys
from pathlib import Path

# The five color choices follow field_encounteffect members 14, 18, 19, 20, 21.
HUES = (0.40, 0.105, 0.045, 0.74, 0.58)

def main(source, directory):
    template = source.read_bytes()
    for index, hue in enumerate(HUES, 26):
        palette = bytearray(template)
        for pos in range(0x28, len(palette), 2):
            value, = struct.unpack_from("<H", template, pos)
            channels = tuple((value >> shift & 31) / 31 for shift in (0, 5, 10))
            original_hue, lightness, saturation = colorsys.rgb_to_hls(*channels)
            if saturation:
                channels = colorsys.hls_to_rgb(hue, lightness, min(1, saturation * 1.5))
                value = sum(round(channel * 31) << shift for channel, shift in zip(channels, (0, 5, 10)))
                struct.pack_into("<H", palette, pos, value)
        (directory / f"{index:04d}_mugshot.bin").write_bytes(palette)

if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
