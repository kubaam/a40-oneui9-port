"""Make ART accept the original compile profiles for jars that were patched after profiling.

ART ignores profile data when the dex checksum differs, so the patched framework ran without
ahead-of-time code. A checksum is replaced only if the number of methods is still the same.

Usage: python fix_profile.py IN.prof OUT.prof JAR...
"""
import struct
import sys
import zipfile
import zlib
from pathlib import Path

HEADER = struct.Struct("<IIII")  # section type, offset, size in file, inflated size
DEX = struct.Struct("<IIIH")  # checksum, type ids, method ids, key length


def jar_dexes(jar: Path) -> dict[str, tuple[int, int]]:
    """Profile key -> (checksum, method count) for every dex in the jar."""
    result: dict[str, tuple[int, int]] = {}
    with zipfile.ZipFile(jar) as archive:
        for info in archive.infolist():
            name = info.filename
            if "/" in name or not (name.startswith("classes") and name.endswith(".dex")):
                continue
            data = archive.read(info)
            base = jar.name if name == "classes.dex" else f"{jar.name}!{name}"
            offset = index = 0
            while offset < len(data):
                size, methods = struct.unpack_from("<I", data, offset + 32)[0], struct.unpack_from("<I", data, offset + 88)[0]
                result[base if index == 0 else f"{base}!{index}"] = (info.CRC, methods)
                if data[offset + 4 : offset + 7] < b"041":  # only v41 files hold several dexes
                    break
                offset, index = offset + size, index + 1
    return result


def fix(data: bytes, dexes: dict[str, tuple[int, int]]) -> tuple[bytes, list[str]]:
    if data[:8] not in (b"pro\x00015\x00", b"pro\x00016\x00"):  # app and boot image profiles, same layout
        raise SystemExit(f"unsupported profile version {data[:8]!r}")
    count = struct.unpack_from("<I", data, 8)[0]
    sections: list[tuple[int, bytes, int]] = []
    log: list[str] = []
    for i in range(count):
        kind, offset, size, inflated = HEADER.unpack_from(data, 12 + HEADER.size * i)
        body = data[offset : offset + size]
        if kind == 0:
            raw = bytearray(zlib.decompress(body) if inflated else body)
            position = 2
            for _ in range(struct.unpack_from("<H", raw, 0)[0]):
                checksum, _types, methods, length = DEX.unpack_from(raw, position)
                key = raw[position + DEX.size : position + DEX.size + length].decode()
                if key in dexes and dexes[key][0] != checksum:
                    if dexes[key][1] != methods:
                        raise SystemExit(f"{key}: {methods} methods in the profile, {dexes[key][1]} in the jar")
                    struct.pack_into("<I", raw, position, dexes[key][0])
                    log.append(f"{key}: {checksum:#010x} -> {dexes[key][0]:#010x}")
                position += DEX.size + length
            body, inflated = (zlib.compress(bytes(raw), 9), len(raw)) if inflated else (bytes(raw), 0)
        sections.append((kind, body, inflated))
    offset = 12 + HEADER.size * count
    head = bytearray(data[:12])
    for kind, body, inflated in sections:
        head += HEADER.pack(kind, offset, len(body), inflated)
        offset += len(body)
    return bytes(head) + b"".join(body for _, body, _ in sections), log


def main() -> None:
    source, target, *jars = map(Path, sys.argv[1:])
    dexes: dict[str, tuple[int, int]] = {}
    for jar in jars:
        dexes |= jar_dexes(jar)
    fixed, log = fix(source.read_bytes(), dexes)
    assert fix(fixed, dexes)[1] == [], "second pass still finds differences"
    target.write_bytes(fixed)
    print("\n".join(log) or "nothing to change")


if __name__ == "__main__":
    main()
