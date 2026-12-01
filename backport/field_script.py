"""Redirect a Diamond field-script entry to appended bytecode, preserving all stock offsets."""
import struct
import sys
from pathlib import Path


def replace_entry(base, body, index):
    entry = index * 4
    end = 0
    while base[end:end + 2] != b"\x13\xfd":
        if end + 4 > len(base):
            raise ValueError("missing field-script directory terminator")
        end += 4
    if not 0 <= entry < end:
        raise ValueError(f"script index {index} is outside the directory")
    output = bytearray(base)
    struct.pack_into("<I", output, entry, len(output) - entry - 4)
    return output + body


def append_entry(base, body, index):
    # Each directory pointer is relative to the byte following the pointer.
    end = 4 * index
    if base[end:end + 2] != b"\x13\xfd":
        raise ValueError(f"expected {index} existing field scripts")
    directory = bytearray()
    for entry in range(0, end, 4):
        offset, = struct.unpack_from("<I", base, entry)
        directory.extend(struct.pack("<I", offset + 4))
    directory.extend(struct.pack("<I", len(base) - end))
    return directory + base[end:] + body


if __name__ == "__main__":
    original, script, index, output, *mode = sys.argv[1:]
    transform = append_entry if mode == ["--append"] else replace_entry
    Path(output).write_bytes(transform(Path(original).read_bytes(), Path(script).read_bytes(), int(index)))
