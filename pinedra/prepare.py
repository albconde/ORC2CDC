#!/usr/bin/env python3
"""prepare.py IMAGEDIR DATADIR outrun2 - the program's disc from a player's own image.

IMAGEDIR holds the GD-ROM image that ArkRetro's converter made from the player's own game: a .gdi with its tracks,
or a .cue with its .bin files. The program reads the disc's data track as 2048-byte sectors from LBA 45000. The
converter writes that track as such an .iso, which is then read where it is; a 2352-byte track is turned into
DATADIR/track03.iso. DATADIR/prepared is written last, naming the track
and the language of the game's text. Exit 0 when done, 1 with a line saying
what is wrong. Exactly STEPS lines "step" for a caller's progress. Python 3's standard library alone."""
import hashlib
import os
import struct
import sys

STEPS = 20
HD = 45000
# a file the game's disc has
MARK = {"outrun2": "COCHE00.DAT"}
NAME = {"outrun2": "OutRun 2"}


# a line of the menu's text in English
ENGLISH = b"Very Hard"


class Stop(Exception):
    pass


def find(folder, name):
    p = os.path.join(folder, name)
    if os.path.exists(p):
        return p
    low = {n.lower(): n for n in os.listdir(folder)}
    if name.lower() not in low:
        raise Stop("the image names %s, which is not there" % name)
    return os.path.join(folder, low[name.lower()])


def tracks(folder):
    """the high-density area's data tracks: (file, sector size, byte offset of its first sector)"""
    names = sorted(os.listdir(folder))
    gdi = [n for n in names if n.lower().endswith(".gdi")]
    cue = [n for n in names if n.lower().endswith(".cue")]
    out = []
    if gdi:
        lines = open(os.path.join(folder, gdi[0]), errors="replace").read().split("\n")[1:]
        for line in lines:
            w = line.replace('"', " ").split()
            if len(w) < 6:
                continue
            lba, kind, size = int(w[1]), int(w[2]), int(w[3])
            if lba >= HD and kind == 4:
                out.append((find(folder, " ".join(w[4:-1])), size, 0))
    elif cue:
        hd = False
        cur = mode = None
        for line in open(os.path.join(folder, cue[0]), errors="replace").read().split("\n"):
            w = line.strip()
            up = w.upper()
            if "HIGH-DENSITY" in up:
                hd = True
            elif up.startswith("FILE"):
                cur = w[w.index('"') + 1:w.rindex('"')] if '"' in w else w.split()[1]
                mode = None
            elif up.startswith("TRACK"):
                mode = up.split()[2] if len(up.split()) > 2 else ""
            elif up.startswith("INDEX 01") and hd and mode and mode.startswith("MODE1"):
                m, s, f = (int(x) for x in up.split()[2].split(":"))
                size = 2048 if mode.endswith("2048") else 2352
                out.append((find(folder, cur), size, ((m * 60 + s) * 75 + f) * size))
    elif any(n.lower().endswith(".chd") for n in names):
        raise Stop("a .chd is not read here: chdman extractcd makes a .cue with its tracks from it")
    else:
        raise Stop("no disc image in %s (a .gdi with its tracks, or a .cue with its .bin files)" % folder)
    if len(out) != 1:
        raise Stop("the image has %d data tracks in its high-density area, ArkRetro's converter makes one" % len(out))
    return out[0]


class Track:
    def __init__(self, path, size, off):
        self.f = open(path, "rb")
        self.size, self.off = size, off
        self.skip = 16 if size == 2352 else 0
        self.n = (os.path.getsize(path) - off) // size

    def sector(self, lba):
        self.f.seek(self.off + (lba - HD) * self.size + self.skip)
        return self.f.read(2048)

    def read(self, lba, n):
        return b"".join(self.sector(lba + i) for i in range((n + 2047) // 2048))[:n]


def root_files(t):
    pvd = t.sector(HD + 16)
    if pvd[1:6] != b"CD001":
        raise Stop("the data track has no ISO 9660 file system: not a disc of ArkRetro's converter")
    r = pvd[156:190]
    d = t.read(struct.unpack_from("<I", r, 2)[0], struct.unpack_from("<I", r, 10)[0])
    files, i = {}, 0
    while i < len(d):
        n = d[i]
        if n == 0:
            i = (i // 2048 + 1) * 2048
            continue
        name = d[i + 33:i + 33 + d[i + 32]].decode("latin-1").split(";")[0]
        files[name.upper()] = (struct.unpack_from("<I", d, i + 2)[0], struct.unpack_from("<I", d, i + 10)[0])
        i += n
    return files


def main(image, data, kind):
    if kind not in MARK:
        raise Stop("the game is outrun2, not %s" % kind)
    path, size, off = tracks(image)
    t = Track(path, size, off)
    files = root_files(t)
    if MARK[kind] not in files:
        raise Stop("the disc has no %s: not a disc of %s from ArkRetro's converter" % (MARK[kind], NAME[kind]))
    if "1ST_READ.BIN" not in files:
        raise Stop("the disc has no 1ST_READ.BIN")
    lba, n = files["1ST_READ.BIN"]
    boot = hashlib.sha1(t.read(lba, n)).hexdigest()
    lang = "en" if "MENU.DAT" in files and ENGLISH in t.read(*files["MENU.DAT"]) else "es"
    os.makedirs(data, exist_ok=True)
    done = 1
    print("step 1 %s disc" % NAME[kind], flush=True)
    if size == 2048 and off == 0:
        disc = os.path.abspath(path)
        if disc.startswith(os.path.abspath(data) + os.sep):
            disc = os.path.relpath(disc, data)
    else:
        disc = "track03.iso"
        tmp = os.path.join(data, disc + ".new")
        with open(tmp, "wb") as o:
            for s in range(t.n):
                o.write(t.sector(HD + s))
                while done < STEPS - 1 and s * (STEPS - 1) >= t.n * done:
                    done += 1
                    print("step %d" % done, flush=True)
        os.replace(tmp, os.path.join(data, disc))
    while done < STEPS - 1:
        done += 1
        print("step %d" % done, flush=True)
    tmp = os.path.join(data, "prepared.new")
    with open(tmp, "w") as o:
        o.write("disc=%s\nkind=%s\nlanguage=%s\nboot_sha1=%s\n" % (disc, kind, lang, boot))
    os.replace(tmp, os.path.join(data, "prepared"))
    print("step %d done" % STEPS, flush=True)


if __name__ == "__main__":
    if len(sys.argv) != 4:
        print(__doc__.split("\n")[0])
        sys.exit(2)
    try:
        main(*sys.argv[1:])
    except (Stop, OSError) as e:
        print("prepare.py: %s" % e)
        sys.exit(1)
