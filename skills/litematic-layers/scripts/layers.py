#!/usr/bin/env python3
"""Show a .litematic one layer at a time, from the bottom up.

The untouched original is kept in <minecraft>/litematic-layers/<id>/original.litematic.
The file in <minecraft>/schematics is rewritten with every block above the current
layer set to air. The region keeps its size and position, so an existing placement in
the game does not move. The last layer restores the original file byte for byte.

Standard library only.
"""
import argparse
import difflib
import gzip
import hashlib
import json
import math
import os
import re
import struct
import sys
import time
from collections import Counter
from pathlib import Path

DEFAULT_MC = Path.home() / "Library/Application Support/minecraft"
AIR = {b"minecraft:air", b"minecraft:cave_air", b"minecraft:void_air"}
MAX_U64 = (1 << 64) - 1


RELOAD = "Reload in the game: M, Loaded Schematics, Reload."


def die(msg, code=1, then=()):
    """Stop. `msg` is for the user. `then` tells the model what to run after the answer."""
    print(msg)
    print("No schematic was changed.")
    print("---")
    for line in then or ("Tell the user the text above. Do not try to fix it.",):
        print(line)
    sys.exit(code)


# ---- NBT. A tag is (type, value). Strings stay bytes, so a round trip is lossless.

FIXED = {1: ">b", 2: ">h", 3: ">i", 4: ">q", 5: ">f", 6: ">d"}
WIDTH = {7: 1, 11: 4, 12: 8}


def nbt_read(data):
    pos = 0

    def take(n):
        nonlocal pos
        if n < 0 or pos + n > len(data):
            raise ValueError("the file is cut short or is not valid NBT")
        out = data[pos:pos + n]
        pos += n
        return out

    def num(fmt):
        return struct.unpack(fmt, take(struct.calcsize(fmt)))[0]

    def payload(t):
        if t in (5, 6):  # keep floats as raw bytes, so NaN bits survive
            return take(4 if t == 5 else 8)
        if t in FIXED:
            return num(FIXED[t])
        if t in WIDTH:
            return take(num(">i") * WIDTH[t])
        if t == 8:
            return take(num(">H"))
        if t == 9:
            et = num(">b")
            return (et, [payload(et) for _ in range(num(">i"))])
        if t == 10:
            out = {}
            while True:
                kt = num(">b")
                if kt == 0:
                    return out
                key = take(num(">H"))
                out[key] = (kt, payload(kt))
        raise ValueError(f"unknown NBT tag type {t}")

    if num(">b") != 10:
        raise ValueError("the file does not start with an NBT compound")
    name = take(num(">H"))
    return name, payload(10)


def nbt_write(name, root):
    out = bytearray()

    def payload(t, v):
        if t in (5, 6):
            out.extend(v)
        elif t in FIXED:
            out.extend(struct.pack(FIXED[t], v))
        elif t in WIDTH:
            out.extend(struct.pack(">i", len(v) // WIDTH[t]) + v)
        elif t == 8:
            out.extend(struct.pack(">H", len(v)) + v)
        elif t == 9:
            et, items = v
            out.extend(struct.pack(">bi", et, len(items)))
            for item in items:
                payload(et, item)
        else:
            for k, (kt, kv) in v.items():
                out.extend(struct.pack(">bH", kt, len(k)) + k)
                payload(kt, kv)
            out.append(0)

    out.extend(struct.pack(">bH", 10, len(name)) + name)
    payload(10, root)
    return bytes(out)


# ---- Litematic

class Region:
    def __init__(self, tag):
        self.tag = tag
        pos = {k: v[1] for k, v in tag[b"Position"][1].items()}
        size = {k: v[1] for k, v in tag[b"Size"][1].items()}
        self.sx, self.sy, self.sz = (abs(size[a]) for a in (b"x", b"y", b"z"))
        self.pos_y = pos[b"y"]
        # A negative size grows down from Position. Blocks are stored from the low corner.
        self.min_y = pos[b"y"] + (size[b"y"] + 1 if size[b"y"] < 0 else 0)
        self.palette = tag[b"BlockStatePalette"][1][1]
        self.names = [p[b"Name"][1] for p in self.palette]
        self.bits = max(2, (len(self.palette) - 1).bit_length())
        self.count = self.sx * self.sy * self.sz
        self.blocks = self._unpack(tag[b"BlockStates"][1])

    def _unpack(self, raw):
        longs = struct.unpack(f">{len(raw) // 8}Q", raw)
        if len(longs) < math.ceil(self.count * self.bits / 64):
            raise ValueError("the block data is shorter than the region size")
        mask, bits, out = (1 << self.bits) - 1, self.bits, []
        for i in range(self.count):
            w, off = divmod(i * bits, 64)
            v = longs[w] >> off
            if off + bits > 64:
                v |= longs[w + 1] << (64 - off)
            out.append(v & mask)
        return out

    def pack(self, blocks, bits, length):
        longs = [0] * max(length, math.ceil(self.count * bits / 64))
        for i, v in enumerate(blocks):
            w, off = divmod(i * bits, 64)
            longs[w] |= (v << off) & MAX_U64
            if off + bits > 64:
                longs[w + 1] |= v >> (64 - off)
        return struct.pack(f">{len(longs)}Q", *longs)

    def layers(self):
        """Yield (schematic y, Counter of block names), low to high, without air."""
        area = self.sx * self.sz
        for y in range(self.sy):
            c = Counter()
            for idx, n in Counter(self.blocks[y * area:(y + 1) * area]).items():
                if self.names[idx] not in AIR:
                    c[self.names[idx].decode()] += n
            yield self.min_y + y, c

    def cut(self, top):
        """Remove everything above schematic y `top` from this region's tag."""
        tag, keep = self.tag, top - self.min_y + 1
        keep = max(0, min(self.sy, keep))
        air = next((i for i, n in enumerate(self.names) if n == b"minecraft:air"), None)
        bits = self.bits
        if air is None:
            air = len(self.palette)
            self.palette.append({b"Name": (8, b"minecraft:air")})
            self.names.append(b"minecraft:air")
            bits = max(2, (len(self.palette) - 1).bit_length())
        n = keep * self.sx * self.sz
        blocks = self.blocks[:n] + [air] * (self.count - n)
        length = len(tag[b"BlockStates"][1]) // 8
        tag[b"BlockStates"] = (12, self.pack(blocks, bits, length if bits == self.bits else 0))
        # Tile entities and ticks count from the low corner.
        for key in (b"TileEntities", b"PendingBlockTicks", b"PendingFluidTicks"):
            if key in tag:
                et, items = tag[key][1]
                tag[key] = (9, (et, [i for i in items if b"y" not in i or i[b"y"][1] < keep]))
        # Entities count from Position, which is the high corner when the size is negative.
        if b"Entities" in tag:
            et, items = tag[b"Entities"][1]

            def below(e):
                if b"Pos" not in e:
                    return True
                et2, p = e[b"Pos"][1]
                y = struct.unpack(">d" if et2 == 6 else ">f", p[1])[0]
                return math.floor(y) + self.pos_y <= top
            tag[b"Entities"] = (9, (et, [e for e in items if below(e)]))
        return sum(1 for i in blocks if self.names[i] not in AIR)


def load(raw):
    try:
        name, root = nbt_read(gzip.decompress(raw))
        regions = [Region(t[1]) for t in root[b"Regions"][1].values()]
    except (ValueError, KeyError, OSError, EOFError, IndexError, struct.error) as e:
        die(f"Cannot read this litematic: {e}")
    return name, root, regions


def layer_table(regions):
    table = {}
    for r in regions:
        for y, c in r.layers():
            if c:
                table.setdefault(y, Counter()).update(c)
    return sorted(table.items())


def render(raw, top):
    name, root, regions = load(raw)
    total = sum(r.cut(top) for r in regions)
    meta = root[b"Metadata"][1]
    if b"TotalBlocks" in meta:
        meta[b"TotalBlocks"] = (3, total)
    if b"TimeModified" in meta:
        meta[b"TimeModified"] = (4, int(time.time() * 1000))
    return gzip.compress(nbt_write(name, root))


# ---- Sessions

def sha(b):
    return hashlib.sha256(b).hexdigest()


def write_atomic(path, data):
    tmp = path.with_name(f".{path.name}.tmp")
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


class Store:
    def __init__(self, mc):
        self.schem = mc / "schematics"
        self.root = mc / "litematic-layers"
        if not self.schem.is_dir():
            die(f"No schematics folder at {self.schem}. Where is the game folder?",
                then=('When the user answers: --mc "<folder>" before the command',))

    def id_for(self, rel):
        slug = re.sub(r"[^a-z0-9]+", "-", rel.lower().removesuffix(".litematic")).strip("-")
        return f"{slug}-{sha(rel.encode())[:6]}"

    def load_state(self, sid):
        p = self.root / sid / "state.json"
        return json.loads(p.read_text()) if p.exists() else None

    def save(self, st):
        write_atomic(self.root / st["id"] / "state.json", json.dumps(st, indent=2).encode())

    def set_active(self, sid):
        write_atomic(self.root / "active", sid.encode())

    def active(self):
        p = self.root / "active"
        st = self.load_state(p.read_text().strip()) if p.exists() else None
        if not st:
            die("No build is active. Which schematic do you want to build?",
                then=('When the user answers: start "<their answer>"',))
        return st

    def original(self, st):
        raw = (self.root / st["id"] / "original.litematic").read_bytes()
        if sha(raw) != st["original_sha"]:
            die("The saved original has changed on disk. Stopped, and wrote nothing.")
        return raw

    def show(self, st, n, force=False, command="next", first=False):
        """Write layers 1 to n into the schematics folder."""
        live = self.schem / st["file"]
        if live.exists():
            h = sha(live.read_bytes())
            if h not in (st["live_sha"], st["original_sha"]) and not force:
                die(f"{live.name} was changed outside this skill since the last step. "
                    "Do you want to overwrite that change, or keep it?", 3,
                    ("Wait for the answer. Do not choose for the user.",
                     f"If they say overwrite: {command} --force",
                     "If they say keep: run nothing."))
        raw = self.original(st)
        table = layer_table(load(raw)[2])
        total = len(table)
        n = max(1, min(total, n))
        data = raw if n == total else render(raw, table[n - 1][0])
        live.parent.mkdir(parents=True, exist_ok=True)
        write_atomic(live, data)
        st.update(layer=n, total=total, live_sha=sha(data))
        self.save(st)
        self.set_active(st["id"])
        self.report(st, table, first)

    def report(self, st, table, first):
        n, total = st["layer"], st["total"]
        y, c = table[n - 1]
        print(f"{st['file']}: layer {n} of {total} (height {y - table[0][0] + 1}), "
              f"{sum(c.values())} blocks in this layer")
        if n > 1:
            gap = y - table[n - 2][0] - 1
            if gap:
                print(f"  Leave {gap} empty layer(s) below this one.")
        for name, k in c.most_common():
            print(f"  {k:>5}  {name.removeprefix('minecraft:')}")
        if n == total:
            print("This is the top layer. The schematics folder has the complete original again.")
        if first:
            print("Load and place the schematic in the game now. Keep that placement for all layers.")
            print("If it is already placed, reload it: M, Loaded Schematics, Reload.")
        else:
            print(RELOAD)


def words(s):
    return re.findall(r"[a-z0-9]+", s.lower())


def find(store, query):
    files = {str(p.relative_to(store.schem)): p for p in sorted(store.schem.rglob("*.litematic"))
             if not p.name.startswith(".")}
    if query in files:
        return query
    q = words(query.lower().removesuffix(".litematic"))
    stems = {rel: words(Path(rel).stem) for rel in files}
    if not q:
        die("Which schematic do you want to build?",
            then=('When the user answers: start "<their answer>"',))
    for test in (lambda s: s == q,
                 lambda s: set(q) <= set(s),
                 lambda s: all(w in "".join(s) for w in q)):
        hits = [rel for rel, s in stems.items() if test(s)]
        if len(hits) == 1:
            return hits[0]
        if hits:
            die(f"More than one schematic matches '{query}'. Which one?\n  "
                + "\n  ".join(hits), 2,
                ["When the user picks one, run its command:"] + [f'start "{h}"' for h in hits])
    lines = [f"No schematic matches '{query}'."]
    then = ['If the user gives another name: start "<their answer>"']
    by = {" ".join(st): rel for rel, st in stems.items()}
    near = [by[k] for k in difflib.get_close_matches(" ".join(q), list(by), 5, 0.4)]
    if near:
        lines += ["Closest names in the schematics folder:"] + [f"  {r}" for r in near]
        then += ["If the user picks a name from the schematics folder, run its command:"]
        then += [f'start "{r}"' for r in near]
    dl = downloads(q)
    if dl:
        if len(dl) == 1:
            lines.append(f"Downloads has {dl[0].name}. Do you want to copy it and start it?")
            then.append('If the user says yes, or "the one from Downloads", run this command:')
        else:
            lines += ["These are in Downloads. Which one do you want to copy and start?"]
            lines += [f"  {p.name}" for p in dl]
            then.append("If the user picks a file from Downloads, run its command:")
        then += [f'start "{p.name}" --from-downloads' for p in dl]
    die("\n".join(lines), 2, then)


def downloads(q):
    return [p for p in sorted((Path.home() / "Downloads").glob("*.litematic"))
            if set(q) <= set(words(p.stem))]


def copy_from_downloads(store, query):
    q = words(query.lower().removesuffix(".litematic"))
    hits = [p for p in downloads(q) if p.name == query] or downloads(q)
    if len(hits) != 1:
        die(f"{len(hits)} files in Downloads match '{query}'."
            + "".join(f"\n  {p.name}" for p in hits), 2,
            ["When the user picks one, run its command:"]
            + [f'start "{p.name}" --from-downloads' for p in hits]
            if hits else ('If the user gives another name: start "<their answer>"',))
    dest = store.schem / hits[0].name
    if not dest.exists():
        write_atomic(dest, hits[0].read_bytes())
        print(f"Copied {hits[0].name} from Downloads.")
    return dest.name


def cmd_start(store, a):
    query = " ".join(a.name)
    rel = copy_from_downloads(store, query) if a.from_downloads else find(store, query)
    sid = store.id_for(rel)
    st = store.load_state(sid)
    live = store.schem / rel
    if st:
        h = sha(live.read_bytes())
        if h == st["live_sha"] or h == st["original_sha"]:
            done = st["layer"] == st["total"]
            print("Already saved. " + ("Starting again from layer 1." if a.restart or done
                                       else f"Continuing at layer {st['layer']}."))
            return store.show(st, 1 if a.restart or done else st["layer"], first=True)
        if not a.new_version:
            die(f"{rel} was changed outside this skill. Is it a new version of the build, "
                "or do you want the saved original back?", 3,
                ("Wait for the answer. Do not choose for the user.",
                 f'If it is a new version: start "{rel}" --new-version',
                 f'If they want the saved original: restore "{rel}" --force'))
        old = store.root / sid / "original.litematic"
        os.replace(old, old.with_name(f"original-{int(time.time())}.litematic"))
    raw = live.read_bytes()
    if not layer_table(load(raw)[2]):
        die("This schematic has no blocks.")
    (store.root / sid).mkdir(parents=True, exist_ok=True)
    write_atomic(store.root / sid / "original.litematic", raw)
    st = {"id": sid, "file": rel, "original_sha": sha(raw), "live_sha": sha(raw), "layer": 0,
          "total": 0}
    if sha((store.root / sid / "original.litematic").read_bytes()) != st["original_sha"]:
        die("The backup copy does not match. Stopped, and did not touch the schematic.")
    store.save(st)
    print("The original is saved.")
    store.show(st, 1, first=True)


def cmd_step(store, a):
    st = store.active()
    if a.cmd == "next" and st["layer"] == st["total"]:
        print(f"{st['file']}: already at the top layer ({st['total']}).")
        return
    n = {"next": st["layer"] + a.n, "back": st["layer"] - a.n, "goto": a.n}[a.cmd]
    store.show(st, n, a.force, f"{a.cmd} {a.n}")


def cmd_restore(store, a):
    if a.name:
        rel = find(store, " ".join(a.name))
        st = store.load_state(store.id_for(rel)) or die(
            f"No layer build exists for {rel}. Its file is as you left it.")
    else:
        st = store.active()
    live = store.schem / st["file"]
    if live.exists() and not a.force:
        if sha(live.read_bytes()) not in (st["live_sha"], st["original_sha"]):
            die(f"{live.name} was changed outside this skill. "
                "Do you want to overwrite that change with the saved original?", 3,
                ("Wait for the answer. Do not choose for the user.",
                 f'If they say yes: restore "{st["file"]}" --force',
                 "If they say no: run nothing."))
    raw = store.original(st)
    write_atomic(live, raw)
    st["live_sha"] = sha(raw)
    store.save(st)
    print(f"{st['file']}: complete original restored. Your place (layer {st['layer']} of "
          f"{st['total']}) is kept.")
    print(RELOAD)


def cmd_status(store, a):
    act = store.root / "active"
    sid = act.read_text().strip() if act.exists() else None
    states = sorted(store.root.glob("*/state.json")) if store.root.exists() else []
    if not states:
        print("No builds saved.")
    for p in states:
        st = json.loads(p.read_text())
        print(f"{'*' if st['id'] == sid else ' '} {st['file']}: layer {st['layer']} of "
              f"{st['total']}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--mc", type=Path, default=DEFAULT_MC, help="the game folder")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("start", help="back up a schematic and show its lowest layer")
    s.add_argument("name", nargs="+")
    s.add_argument("--restart", action="store_true", help="go back to layer 1")
    s.add_argument("--new-version", action="store_true", help="the file is a new build")
    s.add_argument("--from-downloads", action="store_true", help="copy it from Downloads first")
    s.set_defaults(f=cmd_start)
    for c in ("next", "back", "goto"):
        s = sub.add_parser(c)
        s.add_argument("n", type=int, nargs=None if c == "goto" else "?", default=1)
        s.add_argument("--force", action="store_true")
        s.set_defaults(f=cmd_step)
    s = sub.add_parser("restore", help="put the complete original back")
    s.add_argument("name", nargs="*")
    s.add_argument("--force", action="store_true")
    s.set_defaults(f=cmd_restore)
    sub.add_parser("status").set_defaults(f=cmd_status)
    a = ap.parse_args()
    a.f(Store(a.mc.expanduser()), a)


if __name__ == "__main__":
    main()
