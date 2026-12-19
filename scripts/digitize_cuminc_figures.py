"""Digitize the cumulative incidence curves from the original website figures.

Reads data/ALLCASES_cluster_cuminc_cluster_<k>.jpeg (k = 1..7) and writes
data/cuminc_curves_digitized.csv (cluster, time, estimate, conf.low, conf.high,
n.censor), which scripts/cuminc_figures.R can plot until the figures are
regenerated from the tidycmprsk::cuminc() fit itself.

How the curves are read:
  * Calibration: y from the gridlines (0% at row 425, 100% at row 21), x from
    the centres of the tick labels 0, 24, ..., 240.
  * Estimate: image k draws cluster k as a 7 px line. Its top edge, shifted by
    half the line width, gives the level after each jump and its bottom edge
    the level before, so steps land on the right month instead of being
    smeared over the line width. The result is made non-decreasing.
  * 95% CI: the band (cluster colour at 20% opacity) is followed outward from
    the line to the last tinted pixel before plain background.
  * Censoring: '+' marks on the thin version of the curve in the other six
    images, kept where at least half of the images that show the curve agree.
    Marks that overlap in the originals cannot be separated, so these are the
    positions of the visible marks, not a count of censored patients.

The result is checked against the published values in data/endpoint_bcll.csv
(estimate and CI at 12, 24 and 48 months).

Requires numpy and pillow. Run from the repository root:
    python scripts/digitize_cuminc_figures.py
"""
import csv
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

X0, XS = 104.71, 2.9475            # x pixel = XS * months + X0
Y0, YS = 425.0, 404.0              # y pixel = Y0 - YS * incidence
PANEL_ROWS, PANEL_COLS = slice(15, 433), slice(96, 830)
HALF = 3                           # half width of the 7 px highlighted line
REACH = 3                          # a '+' reaches >= 3 px beyond the curve both ways
COLS = {1: (133, 206, 236), 2: (255, 218, 0), 3: (219, 109, 214), 4: (49, 206, 49),
        5: (1, 65, 224), 6: (255, 129, 78), 7: (179, 32, 32)}   # line colours in the originals


def to_months(x): return (x - X0) / XS
def to_value(y): return (Y0 - y) / YS


def load(k):
    path = DATA / f"ALLCASES_cluster_cuminc_cluster_{k}.jpeg"
    return np.asarray(Image.open(path).convert("RGB")).astype(float)


def mix_params(img, colour, base=255.0):
    """Position of each pixel on the base->colour mixing line, and its distance from it."""
    v = np.array(colour, float) - base
    d = img - base
    a = (d @ v) / (v @ v)
    res = np.linalg.norm(d - np.clip(a, 0, 1)[..., None] * v, axis=-1)
    return a, res


def classify(img, min_a=0.3, max_res=45):
    """Label each pixel with the cluster whose line colour explains it best (0 = none).

    Anti-aliased line pixels are the line colour mixed with white, so each
    colour is compared along its white->colour mixing line, not as a point.
    """
    A, R = zip(*(mix_params(img, COLS[k]) for k in range(1, 8)))
    R = np.stack(R)
    R[np.stack(A) < min_a] = np.inf
    best = R.min(axis=0)
    return np.where(np.isfinite(best) & (best < max_res), R.argmin(axis=0) + 1, 0)


def runs(rows):
    if len(rows) == 0:
        return []
    return np.split(rows, np.where(np.diff(rows) > 2)[0] + 1)


def isotonic(y):
    """Pool-adjacent-violators: best non-decreasing fit to y."""
    vals, wts = [], []
    for yi in y:
        vals.append(float(yi)); wts.append(1)
        while len(vals) > 1 and vals[-2] > vals[-1]:
            w = wts[-2] + wts[-1]
            vals[-2:] = [(vals[-2] * wts[-2] + vals[-1] * wts[-1]) / w]
            wts[-2:] = [w]
    return np.repeat(vals, wts)


def running_median(v, k=7):
    out = np.full_like(v, np.nan)
    for i in range(len(v)):
        win = v[max(0, i - k // 2): i + k // 2 + 1]
        win = win[~np.isnan(win)]
        if len(win):
            out[i] = np.median(win)
    return out


def thick_line(lab, k):
    """Top and bottom row of cluster k's thick line in every column."""
    sub = lab[PANEL_ROWS, PANEL_COLS] == k
    top = np.full(sub.shape[1], np.nan); bot = np.full(sub.shape[1], np.nan)
    prev = Y0 - PANEL_ROWS.start
    for x in range(sub.shape[1]):
        rr = [r for r in runs(np.where(sub[:, x])[0]) if len(r) >= 4]
        if not rr:
            continue
        r = min(rr, key=lambda r: abs((r[0] + r[-1]) / 2 - prev))
        if abs((r[0] + r[-1]) / 2 - prev) > 60:
            continue
        top[x], bot[x] = r[0], r[-1]
        prev = (r[0] + r[-1]) / 2
    cols = np.arange(sub.shape[1]) + PANEL_COLS.start
    return cols, top + PANEL_ROWS.start, bot + PANEL_ROWS.start


def band_edges(img, k, cols, top, bot):
    """Rows of the CI band's top and bottom edge in every column."""
    sat = img.max(axis=2) - img.min(axis=2)
    neutral = (sat < 7) & (img.mean(axis=2) > 200)            # white or gridline
    tinted = np.zeros(img.shape[:2], bool)
    for base in (255.0, 235.0):                               # over white or gridline grey
        a, res = mix_params(img, COLS[k], base)
        tinted |= (a > 0.08) & (a < 0.5) & (res < 15)
    hi = np.full(len(cols), np.nan); lo = np.full(len(cols), np.nan)
    rmin, rmax = PANEL_ROWS.start, PANEL_ROWS.stop - 1
    for i, x in enumerate(cols):
        if np.isnan(top[i]):
            continue
        for start, step, out in ((int(top[i]) - 1, -1, hi), (int(bot[i]) + 1, 1, lo)):
            y, last = start, None
            while rmin < y < rmax and not (neutral[y, x] and neutral[y + step, x]):
                if tinted[y, x]:
                    last = y
                y += step
            if last is not None:
                out[i] = last
    return running_median(hi), running_median(lo)


def curve(k, lab, img):
    cols, top, bot = thick_line(lab, k)
    ok = np.where(~np.isnan(top))[0]
    sl = slice(ok[0], ok[-1] + 1)
    cols, top, bot = cols[sl], top[sl], bot[sl]
    n = len(cols)
    after, before = top + HALF, bot - HALF
    est_px = np.full(n, np.nan)
    for i in range(n):
        cand = [v for v in ((after[i - HALF] if i >= HALF else np.nan),
                            (before[i + HALF] if i + HALF < n else np.nan)) if not np.isnan(v)]
        if not cand and not np.isnan(top[i]):
            cand = [(top[i] + bot[i]) / 2]
        if cand:
            est_px[i] = np.mean(cand)
    have = ~np.isnan(est_px)
    est_px = np.interp(np.arange(n), np.where(have)[0], est_px[have])   # occluded columns
    est = isotonic(np.clip(to_value(est_px), 0, 1))
    hi_px, lo_px = band_edges(img, k, cols, top, bot)
    hi = to_value(hi_px - 0.5); lo = to_value(lo_px + 0.5)
    # no tinted pixels beyond the line: the band is hidden under the 7 px line
    hi = np.clip(np.where(np.isnan(hi), est, np.maximum(hi, est)), 0, 1)
    lo = np.clip(np.where(np.isnan(lo), est, np.minimum(lo, est)), 0, 1)
    return cols, est, lo, hi


def censor_times(k, cols, est, labels):
    centre = np.rint(Y0 - YS * est).astype(int)
    votes = np.zeros(len(cols)); seen = np.zeros(len(cols))
    for j, lab in labels.items():
        if j == k:
            continue
        m = lab == k
        for i, (x, c) in enumerate(zip(cols, centre)):
            if not m[c - 2:c + 3, x].any():          # curve not visible here
                continue
            seen[i] += 1
            if not m[c, x]:
                continue
            lo_row = centre[max(0, i - 2): i + 3].min()
            hi_row = centre[max(0, i - 2): i + 3].max()
            y = c
            while y > c - 12 and m[y - 1, x]: y -= 1
            reach_up = lo_row - y
            y = c
            while y < c + 12 and m[y + 1, x]: y += 1
            if reach_up >= REACH and y - hi_row >= REACH:
                votes[i] += 1
    idx = np.where((seen > 0) & (votes >= np.maximum(1, 0.5 * seen)))[0]
    times = []
    for g in np.split(idx, np.where(np.diff(idx) > 1)[0] + 1):
        if len(g):   # a group w columns wide holds about ceil(w / 2) marks
            times += [to_months(np.interp(p, np.arange(len(cols)), cols))
                      for p in np.linspace(g[0], g[-1], int(np.ceil(len(g) / 2)))]
    return np.array(times)


def main():
    images = {k: load(k) for k in range(1, 8)}
    labels = {k: classify(img) for k, img in images.items()}
    rows, check = [], []
    ref = {}
    with open(DATA / "endpoint_bcll.csv", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f, delimiter=";"):
            ref[(int(r["strata"]), int(r["time"]))] = [float(r[c].replace(",", "."))
                                                       for c in ("estimate", "conf.low", "conf.high")]
    for k in range(1, 8):
        cols, est, lo, hi = curve(k, labels[k], images[k])
        t = to_months(cols.astype(float))
        cens = censor_times(k, cols, est, labels)
        # step-function rows: time 0, every change, the last time, and each censoring mark
        pts = {0.0: (0.0, 0.0, 0.0, 0)}
        prev = None
        for i in range(len(t)):
            if t[i] < 0.005:          # the line's left edge reaches past month 0
                continue
            cur = (round(est[i], 4), round(lo[i], 4), round(hi[i], 4))
            if cur != prev or i == len(t) - 1:
                pts[round(max(t[i], 0.0), 2)] = cur + (0,)
                prev = cur
        for tc in cens:
            i = min(np.searchsorted(t, tc, side="right") - 1, len(t) - 1)
            key = round(tc, 2)
            e, l, h, n = pts.get(key, (round(est[i], 4), round(lo[i], 4), round(hi[i], 4), 0))
            pts[key] = (e, l, h, n + 1)
        for time in sorted(pts):
            e, l, h, n = pts[time]
            rows.append((k, f"{time:.2f}", f"{e:.4f}", f"{l:.4f}", f"{h:.4f}", n))
        for m in (12, 24, 48):
            i = np.searchsorted(t, m, side="right") - 1
            check.append((k, m, [100 * (g - r) for g, r in zip((est[i], lo[i], hi[i]), ref[(k, m)])]))
        print(f"cluster {k}: ends at {t[-1]:.1f} months ({100 * est[-1]:.1f}%), {len(cens)} censoring marks")
    out = DATA / "cuminc_curves_digitized.csv"
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["cluster", "time", "estimate", "conf.low", "conf.high", "n.censor"])
        w.writerows(rows)
    err = np.abs(np.array([c[2] for c in check]))
    print(f"wrote {out.relative_to(ROOT)} ({len(rows)} rows)")
    print("difference from data/endpoint_bcll.csv at 12/24/48 months (percentage points):")
    print(f"  estimate: mean {err[:, 0].mean():.2f}, max {err[:, 0].max():.2f}")
    print(f"  95% CI low: mean {err[:, 1].mean():.2f}, max {err[:, 1].max():.2f}")
    print(f"  95% CI high: mean {err[:, 2].mean():.2f}, max {err[:, 2].max():.2f}")


if __name__ == "__main__":
    main()
