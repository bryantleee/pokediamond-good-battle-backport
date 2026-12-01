"""Add the DPE cries to the unused species-numbered banks in Diamond's SDAT."""
import io
import struct
import sys
import wave
from pathlib import Path
from zipfile import ZipFile


def u32(data, offset):
    return struct.unpack_from("<I",data,offset)[0]


def set32(data, offset, value):
    struct.pack_into("<I",data,offset,value)


def make_wave(file):
    with wave.open(io.BytesIO(file)) as wav:
        if wav.getsampwidth()!=1 or wav.getnchannels()!=1:
            raise ValueError("Expected mono, unsigned 8-bit PCM")
        rate=wav.getframerate()
        samples=wav.readframes(wav.getnframes()).translate(bytes(i^128 for i in range(256)))
    samples += bytes(-len(samples)%4)
    size=76+len(samples)
    return (struct.pack("<4sHHIHH4sI",b"SWAR",0xFEFF,0x100,size,16,1,b"DATA",size-16)
            + bytes(32) + struct.pack("<II",1,64)
            + struct.pack("<BBHHHI",0,0,rate,16756991//rate,0,len(samples)//4) + samples)


def build(base, output):
    source=base.read_bytes()
    header=bytearray(source[:64])
    offsets=[struct.unpack_from("<II",header,16+i*8) for i in range(4)]
    symbols,info,fat,files=[bytearray(source[ofs:ofs+size]) for ofs,size in offsets]
    bank_table=u32(info,16)
    wave_table=u32(info,20)
    count=u32(fat,8)
    native_instrument=info[u32(info,bank_table+8):][:4]
    entries=[]
    with ZipFile(Path(__file__).with_name("cries.zip")) as archive:
        for name in sorted(archive.namelist()):
            species=int(Path(name).stem)+8
            bi=bank_table+4+species*4
            wi=wave_table+4+species*4
            if u32(info,bi) or u32(info,wi):
                raise ValueError(f"SDAT species slot {species} is occupied")
            set32(info,bi,len(info))
            info += native_instrument+struct.pack("<4H",species,65535,65535,65535)
            set32(info,wi,len(info))
            info += struct.pack("<I",count+len(entries))
            entries.append(make_wave(archive.read(name)))
    # Preserve every retail file's original alignment after the blocks grow.
    advance=((len(info)-offsets[1][1]+16*len(entries)+31)//32)*32
    info += bytes(advance-(len(info)-offsets[1][1]+16*len(entries)))
    for i in range(count):
        offset=12+16*i
        set32(fat,offset,u32(fat,offset)+advance)
    for data in entries:
        absolute=offsets[3][0]+advance+len(files)
        files.extend(bytes(-absolute%32))
        fat.extend(struct.pack("<4I",offsets[3][0]+advance+len(files),len(data),0,0))
        files.extend(data)
    set32(fat,8,count+len(entries))
    set32(files,8,count+len(entries))
    position=64
    for i,block in enumerate((symbols,info,fat,files)):
        set32(block,4,len(block))
        struct.pack_into("<II",header,16+i*8,position,len(block))
        position += len(block)
    set32(header,8,position)
    output.write_bytes(header+symbols+info+fat+files)


if __name__=="__main__":
    build(*map(Path,sys.argv[1:]))
