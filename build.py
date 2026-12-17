#!/usr/bin/env python3
"""Fox Point Hurricane Barrier: will the gates close for flood control on this high tide?
One row per predicted high water at NOAA 8454000 (Providence), 2010-2025, with weather and water
conditions known 3 hours before it, and a label from the barrier operations log (FOIA, transcribed).
Built for a UCI ML Repository donation. Liam Freaney, with Claude (Opus 5.5), Dec 17 2026. Code MIT; data CC BY 4.0.
Run: ~/Projects/.venv-shared/bin/python build.py  -> out/barrier_hw.csv, out/BUILD.txt"""
import os, json, subprocess, time
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); C = os.path.join(HERE, "cache"); O = os.path.join(HERE, "out")
os.makedirs(C, exist_ok=True); os.makedirs(O, exist_ok=True)
API = "https://api.tidesandcurrents.noaa.gov/api/prod/datagetter"; ST = "8454000"
LOG = os.path.join(HERE, "data", "fox-point-closures-2010-2025.csv")  # gate log; also at DOI 10.5281/zenodo.25019316
Y0, Y1 = 2010, 2025; LEAD = pd.Timedelta("3h"); WIN = pd.Timedelta("3h")


def fetch(product, year, extra=""):
    f = os.path.join(C, f"{product}_{year}.json")
    if not os.path.exists(f) or os.path.getsize(f) < 200:
        url = (f"{API}?product={product}&station={ST}&begin_date={year}0101&end_date={year}1231 23:59"
               f"&datum=MLLW&time_zone=gmt&units=english&format=json&application=barrier-uci{extra}")
        subprocess.run(["curl", "-g", "-s", "-m", "120", "-o", f, url.replace(" ", "%20")], check=False); time.sleep(0.5)
    try:
        j = json.load(open(f))
    except Exception:
        return [], "unreadable"
    return j.get("predictions") or j.get("data") or [], j.get("error", {}).get("message", "")


def series(product, field="v", extra=""):
    out, errs = {}, []
    for y in range(Y0, Y1 + 1):
        rows, err = fetch(product, y, extra)
        if err: errs.append(f"{y}: {err}")
        for r in rows:
            v = r.get(field)
            if v not in (None, ""):
                try: out[pd.Timestamp(r["t"])] = float(v)
                except ValueError: pass
    s = pd.Series(out, dtype=float).sort_index(); return s[~s.index.duplicated()], errs


def main():
    L = []
    hilo, e1 = fetch_hilo()
    hw = hilo[hilo.type == "H"].copy()
    obs, e2 = series("hourly_height")
    prd, e3 = series("predictions", extra="&interval=h")
    ws, e4 = series("wind", "s", "&interval=h"); wd, _ = series("wind", "d", "&interval=h"); wg, _ = series("wind", "g", "&interval=h")
    ap, e5 = series("air_pressure", "v", "&interval=h")
    for n, e in (("hilo", e1), ("hourly_height", e2), ("predictions", e3), ("wind", e4), ("air_pressure", e5)):
        if e: L.append(f"fetch gaps {n}: {len(e)} years with errors, e.g. {e[:2]}")
    surge = (obs - prd).dropna()

    def at(s, t, tol="40min"):
        if s.empty: return np.nan
        i = s.index.get_indexer([t], method="nearest"); k = s.index[i[0]]
        return s.iloc[i[0]] if abs(k - t) <= pd.Timedelta(tol) else np.nan

    def win(s, a, b, fn):
        w = s[a:b]; return fn(w) if len(w) else np.nan

    rows = []
    for t, p in zip(hw.t, hw.v):
        t0 = t - LEAD
        rows.append(dict(
            hw_time_utc=t, pred_hw_ft=p, month=t.tz_localize("UTC").tz_convert("America/New_York").month,
            hour_local=t.tz_localize("UTC").tz_convert("America/New_York").hour,
            obs_ft_t0=at(obs, t0), pred_ft_t0=at(prd, t0), surge_ft_t0=at(surge, t0),
            surge_ft_t0_minus6h=at(surge, t0 - pd.Timedelta("6h")),
            surge_max_ft_prev24h=win(surge, t0 - pd.Timedelta("24h"), t0, np.max),
            wind_speed_kn_t0=at(ws, t0), wind_dir_deg_t0=at(wd, t0), wind_gust_kn_t0=at(wg, t0),
            wind_speed_mean_kn_prev6h=win(ws, t0 - pd.Timedelta("6h"), t0, np.mean),
            pressure_mb_t0=at(ap, t0), pressure_change_mb_prev12h=at(ap, t0) - at(ap, t0 - pd.Timedelta("12h")),
            obs_peak_ft=win(obs, t - pd.Timedelta("90min"), t + pd.Timedelta("90min"), np.max)))
    d = pd.DataFrame(rows)

    # label from the log: closures as UTC intervals; FC = flood control; W = WaterFire; T = pump test (no gate closure times)
    log = pd.read_csv(LOG, dtype=str)
    iv, untimed = [], []
    for _, r in log.iterrows():
        if not (isinstance(r.closed, str) and isinstance(r.opened, str)):
            if isinstance(r.type, str) and r.type.startswith("FC"): untimed.append(r.date)
            continue
        a = ts(r.date, r.closed); b = ts(r.date, r.opened)
        if b <= a: b += pd.Timedelta("1D")
        a = a.tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward").tz_convert("UTC").tz_localize(None)
        b = b.tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward").tz_convert("UTC").tz_localize(None)
        iv.append((a, b, "FC" if r.type.startswith("FC") else r.type))
    def lab(t, kind):
        return int(any(k == kind and a <= t + WIN and b >= t - WIN for a, b, k in iv))
    d["closed_flood_control"] = [lab(t, "FC") for t in d.hw_time_utc]
    d["closed_waterfire"] = [lab(t, "W") for t in d.hw_time_utc]
    # FC closures logged without gate times: label the day's highest observed high water, and say so
    d["label_note"] = ""
    loc = d.hw_time_utc.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.date.astype(str)
    for day in untimed:
        m = loc == day
        if m.any():
            k = d.loc[m, "obs_peak_ft"].idxmax()
            d.loc[k, "closed_flood_control"] = 1; d.loc[m, "label_note"] = "FC logged without gate times; highest high water that day labeled 1"
    fc = [x for x in iv if x[2] == "FC"]
    matched = sum(1 for a, b, k in fc if ((d.hw_time_utc >= a - WIN) & (d.hw_time_utc <= b + WIN)).any())
    d.to_csv(os.path.join(O, "barrier_hw.csv"), index=False, float_format="%.3f")
    L += [f"rows (predicted high waters {Y0}-{Y1}): {len(d):,}",
          f"closed_flood_control = 1: {d.closed_flood_control.sum()}  | closed_waterfire = 1: {d.closed_waterfire.sum()}",
          f"FC closures logged without times (day-level label): {len(untimed)} {untimed}",
          f"FC closures in log with times: {len(fc)}; matched to at least one high water within +/-3h: {matched}",
          "missing share per column:", (d.isna().mean().round(3)).to_string()]
    open(os.path.join(O, "BUILD.txt"), "w").write("\n".join(L) + "\n"); print("\n".join(L))


def ts(day, hm):
    """log clock time; the log writes midnight as 24:00"""
    h, m = hm.strip().split(":")[:2]
    return pd.Timestamp(day) + pd.Timedelta(hours=int(h), minutes=int(m))


def fetch_hilo():
    out, errs = [], []
    for y in range(Y0, Y1 + 1):
        rows, err = _hilo(y)
        if err: errs.append(f"{y}: {err}")
        out += rows
    h = pd.DataFrame(out); h["t"] = pd.to_datetime(h.t); h["v"] = h.v.astype(float)
    return h.drop_duplicates("t").sort_values("t").reset_index(drop=True), errs


def _hilo(y):
    f = os.path.join(C, f"hilo_{y}.json")
    if not os.path.exists(f) or os.path.getsize(f) < 200:
        url = (f"{API}?product=predictions&station={ST}&begin_date={y}0101&end_date={y}1231&datum=MLLW&time_zone=gmt"
               "&units=english&interval=hilo&format=json&application=barrier-uci")
        subprocess.run(["curl", "-g", "-s", "-m", "120", "-o", f, url], check=False); time.sleep(0.5)
    try:
        j = json.load(open(f))
    except Exception:
        return [], "unreadable"
    return j.get("predictions", []), j.get("error", {}).get("message", "")


if __name__ == "__main__":
    main()
