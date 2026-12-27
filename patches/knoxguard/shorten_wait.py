"""Shorten Knox Guard's wait for its security service from 25 s to 1 s per call.

The A40 has no ISehKg30 service, so the system server waited 3 x 25 s at every start. Only the
time limit changes: the call still fails with the same error and Knox Guard handles it as before.

Usage: python shorten_wait.py services.jar OUT.jar
"""
import hashlib
import struct
import sys
import zipfile
import zlib
from pathlib import Path

# sget-object v7, TimeUnit.MILLISECONDS; const-wide/16 v8, #25000; invoke-interface {v11, v8, v9, v7}, Future.get
OLD = bytes.fromhex("1608a861")
NEW = b"\x16\x08" + struct.pack("<H", 1000)
AFTER = b"\x72\x40"  # invoke-interface with 4 registers
REGISTERS = b"\x8b\x79"


def dex_ranges(data: bytes) -> list[tuple[int, int]]:
    ranges, offset = [], 0
    while offset < len(data):
        size = struct.unpack_from("<I", data, offset + 32)[0]
        ranges.append((offset, size))
        offset += size
    return ranges


def digests(data: bytes, offset: int, size: int) -> tuple[bytes, int]:
    signature = hashlib.sha1(data[offset + 32 : offset + size]).digest()
    checksum = zlib.adler32(signature + data[offset + 32 : offset + size])
    return signature, checksum


def patch_dex(data: bytes) -> bytes:
    hits = []
    position = data.find(OLD)
    while position >= 0:
        if data[position + 4 : position + 6] == AFTER and data[position + 8 : position + 10] == REGISTERS:
            hits.append(position)
        position = data.find(OLD, position + 1)
    if len(hits) != 1:
        raise SystemExit(f"expected one 25 s wait, found {len(hits)}")
    out = bytearray(data)
    out[hits[0] : hits[0] + 4] = NEW
    for offset, size in dex_ranges(data):
        if offset <= hits[0] < offset + size:
            signature, checksum = digests(data, offset, size)
            if data[offset + 12 : offset + 32] != signature or struct.unpack_from("<I", data, offset + 8)[0] != checksum:
                raise SystemExit("the original dex header does not match its content")
            signature, checksum = digests(bytes(out), offset, size)
            out[offset + 12 : offset + 32] = signature
            struct.pack_into("<I", out, offset + 8, checksum)
    return bytes(out)


def main() -> None:
    source, target = map(Path, sys.argv[1:])
    raw = bytearray(source.read_bytes())
    with zipfile.ZipFile(source) as archive:
        info = archive.getinfo("classes.dex")
        if info.compress_type != zipfile.ZIP_STORED:
            raise SystemExit("classes.dex is compressed, expected it stored")
        dex = archive.read(info)
        directory = archive.start_dir
    patched = patch_dex(dex)
    name_length, extra_length = struct.unpack_from("<HH", raw, info.header_offset + 26)
    start = info.header_offset + 30 + name_length + extra_length
    assert raw[start : start + len(dex)] == dex
    raw[start : start + len(dex)] = patched
    old, new = struct.pack("<I", info.CRC), struct.pack("<I", zlib.crc32(patched))
    places = [info.header_offset + 14]
    entry = raw.find(b"PK\x01\x02", directory)
    while raw[entry + 46 : entry + 46 + struct.unpack_from("<H", raw, entry + 28)[0]] != b"classes.dex":
        entry = raw.find(b"PK\x01\x02", entry + 4)
    places.append(entry + 16)
    for place in places:
        if raw[place : place + 4] == old:
            raw[place : place + 4] = new
        elif raw[place : place + 4] != bytes(4):
            raise SystemExit("unexpected checksum in the zip header")
    target.write_bytes(raw)
    with zipfile.ZipFile(target) as archive:
        assert archive.testzip() is None
        assert archive.read("classes.dex") == patched
    print(f"patched, classes.dex checksum {info.CRC:#010x} -> {zlib.crc32(patched):#010x}")


if __name__ == "__main__":
    main()
