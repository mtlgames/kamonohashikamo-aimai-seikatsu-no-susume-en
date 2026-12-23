"""Put redrawn textures (gfx/out/**/<folder>/<file>__<texture>.png, tools/gfx.py) back into the archives; build.py calls this.

    python -X utf8 tools/texin.py          encode every redrawn texture, print the mean colour error of each, exit 1 when one is
                                           over LIMIT or belongs to no texture

Sizes, formats and offsets stay as they are. Formats 1 and 4 keep the dump's palette, so a redraw may only use the colours
of the original picture (blends included). Format 5 (4x4 blocks) keeps every block whose pixels didn't change; palette
entries that only changed blocks used are free again and take the colours of the new blocks.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

import tex

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "gfx" / "out"
LIMIT = 13.0  # mean absolute error per channel over the changed opaque pixels; up to here nothing shows on the sheets


def redrawn():
    """texture id ("menu/idi001__idi001") -> PNG path"""
    return {f"{p.parent.name}/{p.stem}": p for p in sorted(OUT.glob("*/*/*.png"))}


def to555(c):
    c = np.clip(np.round(np.asarray(c, dtype=float) * 31 / 255), 0, 31).astype(np.uint16)
    return c[..., 0] | c[..., 1] << 5 | c[..., 2] << 10


def nearest(px, pal):
    """index of the nearest colour of pal (n, 3) for each pixel of px (m, 3)"""
    return ((px[:, None].astype(int) - pal[None].astype(int)) ** 2).sum(-1).argmin(1)


def flat(s, d, old, new):
    """Formats 1 (5-bit index, 3-bit alpha) and 4 (8-bit index)."""
    data = np.frombuffer(d[s.base:s.base + s.size], np.uint8).copy()
    changed = (old != new).any(-1).reshape(-1)
    px = new.reshape(-1, 4)[changed]
    pal = tex.rgb(np.frombuffer(d[s.palbase:s.palend], "<u2")[:32 if s.fmt == 1 else 256])
    if s.fmt == 1:
        data[changed] = nearest(px[:, :3], pal) | np.round(px[:, 3].astype(float) * 7 / 255).astype(int) << 5
    else:
        first = 1 if s.c0 else 0
        idx = nearest(px[:, :3], pal[first:]) + first
        data[changed] = np.where(px[:, 3] < 128, 0, idx) if s.c0 else idx
    d[s.base:s.base + s.size] = data.tobytes()


def ramps(pal, at, mode):
    """The colours blocks can use with palette offset `at` (in pairs): (n, 4, 3) float."""
    c = tex.rgb(pal[np.minimum(at[:, None] * 2 + np.arange(4), len(pal) - 1)]).astype(float)
    if mode == 3:
        c[:, 2], c[:, 3] = (c[:, 0] * 5 + c[:, 1] * 3) // 8, (c[:, 0] * 3 + c[:, 1] * 5) // 8
    return c


def fit(px, k):
    """k colours for the pixels (n, 3): exact when there are few, else k-means from spread-out seeds."""
    uniq, count = np.unique(px, axis=0, return_counts=True)
    c = uniq[[count.argmax()]].astype(float)
    while len(c) < min(k, len(uniq)):
        far = (((uniq[:, None] - c[None]) ** 2).sum(-1).min(1) * count).argmax()
        c = np.vstack([c, uniq[far]])
    for _ in range(8):
        near = ((uniq[:, None] - c[None]) ** 2).sum(-1).argmin(1)
        c = np.array([np.average(uniq[near == i], axis=0, weights=count[near == i]) if (near == i).any() else c[i]
                      for i in range(len(c))])
    near = ((uniq[:, None] - c[None]) ** 2).sum(-1).argmin(1)
    for i in range(len(c)):  # a flat background stays exact: averaged with the letters' edges it showed as a faint block
        mine = np.where(near == i, count, 0)
        if mine.max() * 2 > mine.sum():
            c[i] = uniq[mine.argmax()]
    return np.vstack([c, np.repeat(c[-1:], k - len(c), 0)])


def blocks4(s, d, old, new):
    """Format 5: 2-bit texels in 4x4 blocks, each with a palette offset and a mode (0: 3 colours and clear, 2: 4 colours,
    3: 2 colours and 2 blends)."""
    n = s.w * s.h // 16
    cut = lambda a: a.reshape(s.h // 4, 4, s.w // 4, 4, 4).swapaxes(1, 2).reshape(n, 16, 4)
    a, b = cut(old), cut(new)
    changed = np.flatnonzero((a != b).any((1, 2)))
    words = np.frombuffer(d[s.base:s.base + n * 4], "<u4").copy()
    info = np.frombuffer(d[s.info:s.info + n * 2], "<u2").copy()
    pal = np.frombuffer(d[s.palbase:s.palend], "<u2").copy()
    pairs = len(pal) // 2
    used = np.zeros(pairs + 2, bool)
    for i in np.setdiff1d(np.arange(n), changed):
        at = info[i] & 0x3FFF
        used[at:at + (1 if info[i] >> 14 in (1, 3) else 2)] = True
    free = [p for p in range(pairs - 1) if not used[p] and not used[p + 1]]

    clear = b[changed, :, 3] < 128
    px = b[changed, :, :3].astype(float)
    same = (px[:, :, None] == px[:, None]).all(-1).sum(-1)  # the block's common colours weigh more: flat areas stay flat
    best = np.full(len(changed), np.inf)
    pick = np.zeros((len(changed), 2), int)

    def offer(at, mode, which):
        """Try palette offsets `at` in this mode on the changed blocks `which`."""
        if not len(at) or not len(which):
            return
        c = ramps(pal, at, mode)[:, :3 if mode == 0 else 4]
        for k in which:
            e = (((px[k][None, :, None] - c[:, None]) ** 2).sum(-1).min(-1) * same[k] * ~clear[k]).sum(-1)
            j = e.argmin()
            if e[j] < best[k]:
                best[k], pick[k] = e[j], (at[j], mode)

    solid, holed = np.flatnonzero(~clear.any(1)), np.flatnonzero(clear.any(1))
    whole = np.flatnonzero(used[:-2] & used[1:-1])  # both pairs belong to unchanged blocks: they keep their colours
    offer(whole, 2, solid)
    offer(whole, 0, holed)
    offer(np.flatnonzero(used[:-2]), 3, solid)
    while free and best.size and best.max() > 0:
        k = best.argmax() if np.isfinite(best).all() else np.flatnonzero(~np.isfinite(best))[0]
        if clear[k].all():
            best[k], pick[k] = 0, (0, 0)
            continue
        p = free[0]
        free = [q for q in free if q > p + 1]
        colours = to555(fit(px[k][~clear[k]], 3 if clear[k].any() else 4))
        pal[p * 2:p * 2 + len(colours)] = colours
        before = best[k]
        offer(np.array([p]), 2, solid)
        offer(np.array([p]), 0, holed)
        if best[k] >= before:  # no gain from its own palette: the rest is rounding to 15 bits
            break
    if not np.isfinite(best).all():
        raise ValueError(f"{s.name}: no palette for {(~np.isfinite(best)).sum()} blocks")
    for k, i in enumerate(changed):
        at, mode = pick[k]
        c = ramps(pal, np.array([at]), mode)[0][:3 if mode == 0 else 4]
        idx = np.where(clear[k], 3, nearest(px[k], c)).astype(np.uint32)
        words[i] = (idx << np.arange(0, 32, 2, dtype=np.uint32)).sum(dtype=np.uint32)
        info[i] = at | mode << 14
    d[s.base:s.base + n * 4], d[s.info:s.info + n * 2], d[s.palbase:s.palend] = words.tobytes(), info.tobytes(), pal.tobytes()


def member(data, rel, pngs, done=None):
    """An archive member with its redrawn textures. rel: "menu/idi001"; done collects (id, error)."""
    d = bytearray(data)
    for k, (s, old) in enumerate(list(tex.slots(data))):
        key = f"{rel}__{s.name}"
        if key not in pngs:
            continue
        new = np.asarray(Image.open(pngs[key]).convert("RGBA"))
        if new.shape != old.shape:
            raise ValueError(f"{pngs[key]}: {new.shape[1]}x{new.shape[0]}, the texture is {s.w}x{s.h}")
        hidden = (old[..., 3] == 0) & (new[..., 3] == 0)
        new = np.where(hidden[..., None], old, new)
        (blocks4 if s.fmt == 5 else flat)(s, d, old, new)
        if done is not None:
            got = list(tex.slots(bytes(d)))[k][1].astype(int)
            look = (old != new).any(-1) & (new[..., 3] > 128)
            err = np.abs(got - new)[look][:, :3].mean() if look.any() else 0.0
            done.append((key, err))
    return bytes(d)


def archive(path, data, pngs, done=None):
    """tex.pack input for the archive at path ("menu/idi001.bin")."""
    rel = path.removesuffix(".bin")
    touch = any(k.startswith(rel + "__") for k in pngs)
    return [(name, member(data[o:o + size], rel, pngs, done) if touch and data[o:o + 4] in (b"BMD0", b"BTX0")
             else data[o:o + size]) for name, o, size in tex.members(data)]


def encoded(job):
    """One archive file: ([(member name, data)], [(id, error)])"""
    rel, pngs = job
    done = []
    return archive(rel + ".bin", (tex.FS / (rel + ".bin")).read_bytes(), pngs, done), done


def encode_all(pngs):
    """rel -> encoded(), side by side"""
    files = sorted({k.split("__")[0] for k in pngs})
    jobs = [(f, {k: p for k, p in pngs.items() if k.startswith(f + "__")}) for f in files]
    if len(jobs) < 8:
        return dict(zip(files, map(encoded, jobs)))
    with ProcessPoolExecutor(6) as pool:
        return dict(zip(files, pool.map(encoded, jobs, chunksize=4)))


def main():
    pngs = redrawn()
    done = [x for _, d in encode_all(pngs).values() for x in d]
    lost = pngs.keys() - {k for k, _ in done}
    bad = [f"{k}: colour error {e:.1f}" for k, e in done if e > LIMIT] + [f"{k}: no such texture" for k in sorted(lost)]
    print("\n".join(bad))
    print(f"{len(done)} textures, worst error {max((e for _, e in done), default=0):.1f}, {len(bad)} problems")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
