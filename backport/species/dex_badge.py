"""Append a Fairy entry badge to Diamond's Pokédex sprite bank."""
import struct
import sys
from pathlib import Path


def pixel(data, width, x, y):
    offset = (y // 8 * (width // 8) + x // 8) * 32 + (y % 8) * 4 + (x % 8) // 2
    return (data[offset] >> (4 * (x % 2))) & 15


def tiles(width, at):
    result = bytearray()
    for ty in range(2):
        for tx in range(width // 8):
            for y in range(8):
                for x in range(0, 8, 2):
                    result.append(at(8*tx+x,8*ty+y) | (at(8*tx+x+1,8*ty+y) << 4))
    return result


def sections(image):
    offset = 16
    while offset < len(image):
        size = struct.unpack_from("<I",image,offset+4)[0]
        yield image[offset:offset+4], bytearray(image[offset+8:offset+size])
        offset += size


def nitro(header, blocks):
    result = bytearray(header[:16])
    for name, data in blocks:
        result += name + struct.pack("<I",len(data)+8) + data
    struct.pack_into("<I",result,8,len(result))
    return result


def add_label(data, count):
    text = data[count*4:]
    return data[:count*4]+struct.pack("<I",len(text))+text+b"Fairy\0"


def generate(folder, fairy_path, output):
    def source(n, ext): return (folder/f"narc_{n:04d}.{ext}").read_bytes()
    gfx = source(90,"NCGR")
    cell = source(88,"NCER")
    anim = source(89,"NANR")
    fairy = fairy_path.read_bytes()[48:]
    original = gfx[48:]
    assert len(original) % 128 == 0
    char_index = len(original)//128
    # Use the loaded palette with the closest light, medium and dark fairy
    # shades. Preserve its white label and dark outline colors.
    palettes = list(struct.iter_unpack("<16H",source(13,"NCLR")[40:]))[:4]
    target = ((27,17,24),(31,23,28),(22,12,21))
    def match(colors, shade):
        def distance(n):
            return sum((((colors[n] >> shift) & 31) - v)**2 for shift,v in zip((0,5,10),shade))
        color = min(range(1,13),key=distance)
        return distance(color),color
    choices = [[match(colors,shade) for shade in target] for colors in palettes]
    palette = min(range(len(choices)),key=lambda i:sum(d for d,_ in choices[i]))
    body = [0]+[n for _,n in choices[palette]]
    def at(x,y):
        normal = pixel(original if x<32 else original[256:],32 if x<32 else 16,x if x<32 else x-32,y)
        if 4 <= x < 44 and 3 <= y <= 12: normal = 1
        if 8 <= x < 40 and 4 <= y <= 11:
            letter = pixel(fairy,32,x-8,y)
            if letter in (14,15): normal = 29-letter
        return body[normal] if normal <= 3 else normal
    name, chars = next(sections(gfx))
    badge = tiles(32,at) + tiles(16,lambda x,y:at(x+32,y))
    struct.pack_into("<I",chars,16,len(original)+len(badge))
    output.mkdir(parents=True,exist_ok=True)
    (output/"0090.NCGR").write_bytes(nitro(gfx,[(name,chars+badge)]))

    blocks = list(sections(cell))
    bank = blocks[0][1]
    count, = struct.unpack_from("<H",bank)
    cells = 24 + 16*count
    assert count==18 and struct.unpack_from("<I",bank,4)[0]==24
    record = bytearray(bank[24:40])
    struct.pack_into("<I",record,4,len(bank)-cells)
    sprites = bytearray(bank[cells:cells+12])
    for index, tile in ((4,char_index),(10,char_index+2)):
        struct.pack_into("<H",sprites,index,palette<<12 | tile)
    struct.pack_into("<H",bank,0,count+1)
    blocks[0] = (blocks[0][0],bank[:cells]+record+bank[cells:]+sprites)
    blocks[1] = (blocks[1][0],add_label(blocks[1][1],count))
    (output/"0088.NCER").write_bytes(nitro(cell,blocks))

    blocks = list(sections(anim))
    bank = blocks[0][1]
    sequences, frames, properties = struct.unpack_from("<3I",bank,4)
    assert (sequences,frames,properties)==(24,24+count*16,24+count*24)
    sequence = bytearray(bank[sequences:sequences+16])
    frame = bytearray(bank[frames:frames+8])
    entry = bytearray(bank[properties:properties+4])
    struct.pack_into("<I",sequence,12,count*8)
    struct.pack_into("<I",frame,0,count*4)
    struct.pack_into("<H",entry,0,count)
    struct.pack_into("<2H3I",bank,0,count+1,count+1,sequences,frames+16,properties+24)
    blocks[0] = (blocks[0][0],bank[:frames]+sequence+bank[frames:properties]+frame+bank[properties:]+entry)
    blocks[1] = (blocks[1][0],add_label(blocks[1][1],count))
    (output/"0089.NANR").write_bytes(nitro(anim,blocks))


if __name__ == "__main__":
    generate(*(Path(arg) for arg in sys.argv[1:]))
