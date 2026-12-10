#!/usr/bin/env python3
"""analyze.py — أول تحليل لـ CSV اللي جا من tools/serial_logger.py.

Usage:
    python analyze.py data/raw/2026-12-10_143000_dht11.csv
    python analyze.py data/raw/…_dht11.csv --column temp_c --z 3
    python analyze.py --demo            # بيانات مصنوعة (synthetic) باش تجرب بلا ESP32

كيعطيك:
    1. ملخص لكل عمود رقمي: count, min, max, mean, std
    2. Gaps: فين وقف التسجيل (> 3× المدة العادية)
    3. Outliers: قيم بعيدة على المتوسط بأكثر من z × std
    4. PNG: رسم لكل عمود (حدا الـ CSV)
"""
import argparse
import sys
from pathlib import Path

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    import pandas as pd
except ImportError:
    sys.exit("ناقصين: pip install -r 08-data-science/01-first-dataset/requirements.txt")

SERIES = "#257de0"
CRITICAL = "#dc3c3d"
TEXT2 = "#666666"
GRID = "#e6e6e6"
IGNORE = {"millis"}   # عداد ديال ESP32، ماشي قياس


# ---------------------------------------------------------------- load
def load(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    if "host_time" not in df.columns:
        sys.exit("❌ ما لقيتش host_time — واش هاد CSV جا من serial_logger.py؟")
    df["host_time"] = pd.to_datetime(df["host_time"])
    return df.set_index("host_time").sort_index()


def demo() -> pd.DataFrame:
    """ساعة ديال DHT11 مصنوعة: دورة صغيرة + noise + 3 قفزات + gap ديال 5 دقايق."""
    rng = np.random.default_rng(7)
    t = pd.date_range("2026-01-01 14:00", periods=1800, freq="2s")
    temp = 22 + 0.8 * np.sin(np.arange(1800) / 300) + rng.normal(0, 0.1, 1800)
    hum = 48 - 2 * np.sin(np.arange(1800) / 300) + rng.normal(0, 0.4, 1800)
    temp[[400, 900, 1500]] = [30.0, 14.5, 29.0]          # أخطاء ديال الحساس
    df = pd.DataFrame({"millis": np.arange(1800) * 2000, "temp_c": temp.round(1),
                       "humidity": hum.round(1)}, index=t)
    df.index.name = "host_time"
    return df.drop(df.index[1000:1150])                  # الكابل تحيد 5 دقايق


# ---------------------------------------------------------------- analysis
def numeric_columns(df):
    return [c for c in df.columns if c not in IGNORE and pd.api.types.is_numeric_dtype(df[c])]


def summary(df, cols):
    return df[cols].agg(["count", "min", "max", "mean", "std"]).T.round(2)


def gaps(df, factor=3.0):
    """فترات بلا بيانات أطول من factor × المدة العادية (median)."""
    dt = df.index.to_series().diff().dropna()
    if dt.empty:
        return []
    normal = dt.median()
    big = dt[dt > factor * normal]
    return [(end - d, end, d) for end, d in big.items()]


def outliers(series: pd.Series, z=3.0):
    s = series.dropna()
    std = s.std()
    if len(s) < 10 or not std:
        return s.iloc[0:0]
    score = (s - s.mean()) / std
    return s[score.abs() >= z]


# ---------------------------------------------------------------- plot
def break_gaps(series: pd.Series, gap_list) -> pd.Series:
    """كنزيدو NaN فوسط كل gap → الخط كيتقطع (ما نرسموش بيانات ما كايناش)."""
    if not gap_list:
        return series
    holes = pd.Series(np.nan, index=[start + (end - start) / 2 for start, end, _ in gap_list])
    return pd.concat([series, holes]).sort_index()


def plot(series: pd.Series, bad: pd.Series, title: str, out: Path, gap_list=()):
    fig, ax = plt.subplots(figsize=(8, 3), dpi=150)
    line = break_gaps(series, gap_list)
    ax.plot(line.index, line.values, color=SERIES, linewidth=1.5)
    if len(bad):
        ax.scatter(bad.index, bad.values, s=36, color=CRITICAL, zorder=3,
                   edgecolors="white", linewidths=1.5)
        ax.annotate(f"{len(bad)} outlier(s)", xy=(bad.index[0], bad.values[0]),
                    xytext=(8, 0), textcoords="offset points", fontsize=8, color=TEXT2)
    ax.set_title(title, loc="left", fontsize=10)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    ax.tick_params(colors=TEXT2, labelsize=8)
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)


# ---------------------------------------------------------------- main
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="CSV ديال ESP32 → ملخص + outliers + رسوم")
    ap.add_argument("csv", nargs="?", type=Path)
    ap.add_argument("--column", help="غير هاد العمود (default: كلشي)")
    ap.add_argument("--z", type=float, default=3.0, help="عتبة outlier (default 3)")
    ap.add_argument("--demo", action="store_true", help="بيانات مصنوعة للتجربة")
    ap.add_argument("--out", type=Path, help="فين نحطو PNG (default: حدا CSV)")
    args = ap.parse_args(argv)

    if args.demo:
        df, name, out_dir = demo(), "demo (synthetic data)", args.out or Path(".")
    elif args.csv:
        df, name = load(args.csv), args.csv.stem
        out_dir = args.out or args.csv.parent
    else:
        ap.error("عطيني CSV ولا --demo")

    cols = numeric_columns(df)
    if args.column:
        if args.column not in cols:
            ap.error(f"'{args.column}' ماشي عمود رقمي. الموجودين: {', '.join(cols)}")
        cols = [args.column]
    if not cols:
        print("❌ ما كاين حتى عمود رقمي.")
        return 1

    span = df.index[-1] - df.index[0]
    print(f"📄 {name}: {len(df)} سطر · {span} · من {df.index[0]} حتى {df.index[-1]}\n")
    print("📊 ملخص")
    print(summary(df, cols).to_string(), "\n")

    g = gaps(df)
    print(f"⏸️  Gaps: {len(g)}")
    for start, end, d in g:
        print(f"   {start:%H:%M:%S} → {end:%H:%M:%S}  ({d})")
    print()

    out_dir.mkdir(parents=True, exist_ok=True)
    for c in cols:
        bad = outliers(df[c], args.z)
        print(f"🚨 {c}: {len(bad)} outlier(s) (|z| ≥ {args.z})")
        for t, v in bad.items():
            print(f"   {t:%H:%M:%S}  {v}")
        png = out_dir / f"{name.split()[0]}_{c}.png"
        plot(df[c], bad, f"{c} — {name} · {len(df[c].dropna())} readings", png, g)
        print(f"   🖼️  {png}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
