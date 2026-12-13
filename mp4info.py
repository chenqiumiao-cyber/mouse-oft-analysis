# -*- coding: utf-8 -*-
"""读取 MP4 的时长与分辨率（解析 moov/mvhd/tkhd/stsd，不依赖 ffmpeg）。"""
import os
import struct
import sys


def boxes(data, start, end):
    i = start
    while i + 8 <= end:
        size = struct.unpack(">I", data[i:i + 4])[0]
        typ = data[i + 4:i + 8].decode("latin-1")
        if size == 1:
            size = struct.unpack(">Q", data[i + 8:i + 16])[0]
        if size == 0:
            size = end - i
        if size < 8:
            break
        yield typ, i + 8, i + size
        i += size


def find(data, path, start=0, end=None):
    end = len(data) if end is None else end
    for typ, s, e in boxes(data, start, end):
        if typ == path[0]:
            if len(path) == 1:
                return s, e
            got = find(data, path[1:], s, e)
            if got:
                return got
    return None


def info(path):
    with open(path, "rb") as f:
        data = f.read()
    res = {"file": os.path.basename(path), "bytes": len(data)}
    mv = find(data, ["moov", "mvhd"])
    if mv:
        s, _ = mv
        ver = data[s]
        if ver == 0:
            ts, dur = struct.unpack(">II", data[s + 12:s + 20])
        else:
            ts, dur = struct.unpack(">IQ", data[s + 20:s + 32])
        res["duration_s"] = round(dur / ts, 1) if ts else None
    st = find(data, ["moov", "trak", "mdia", "minf", "stbl", "stsd"])
    if st:
        s, _ = st
        # stsd: version/flags(4) + entry_count(4) then sample entry
        entry = s + 8
        size, typ = struct.unpack(">I4s", data[entry:entry + 8])
        w, h = struct.unpack(">HH", data[entry + 32:entry + 36])
        res["codec"] = typ.decode("latin-1").strip()
        res["size"] = f"{w}x{h}"
    return res


if __name__ == "__main__":
    for p in sys.argv[1:]:
        try:
            r = info(p)
            print(f"{r['file']}: {r.get('duration_s')} s, {r.get('size')}, {r.get('codec')}, "
                  f"{r['bytes']/1048576:.1f} MB")
        except Exception as e:
            print(f"{p}: ERROR {e}")
