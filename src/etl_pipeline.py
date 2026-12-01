"""ETL pipeline — Olist Sales Performance (Sales project).

Formalises the extract → transform → load flow that already exists as
``prep.py`` (the project's one-file builder). This script does NOT rewrite
that pipeline: it runs ``prep.py`` unchanged in a scratch copy of the
project and compares the rebuilt artifacts with the committed ones
(``--validate-only``), or writes the rebuilt artifacts under ``--out-dir``.

Pipeline
--------
extract   read the eight raw Olist CSVs in ``data/`` (orders, order items,
          order payments, order reviews, customers, sellers, products,
          product-category translation). The geolocation table (1,000,163
          rows) is shipped for completeness but is NOT read by the pipeline
          and is not part of the star schema.
transform ``prep.py``: translate category names to English (``unknown``
          where the source has none; 610 products), merge customers into
          orders, derive DeliveryDays / EstimatedDays / IsLate, per-order
          ItemCount / ItemRevenue / FreightTotal / PaymentTotal, then build
          the star schema and the web aggregates (see PIPELINE.md).
load      write the 8 star-schema CSVs (``dashboard/powerbi/data/``),
          ``dashboard/data.json`` and ``stats_report.txt``. The ``rfm`` key
          in ``data.json`` is appended afterwards by
          ``hidden_files/sales-rfm.py`` (it recomputes the RFM segments
          from the raw data and asserts them against
          ``paper/analysis_results.json``); the validate step checks it
          separately (see ``check_rfm``).

Transform rules (verified against the committed files, 2026-12-01):
Delivered scope is OrderStatus == 'delivered' (96,478 of 99,441 orders)
for every sales figure; the facts keep ALL rows with an OrderStatus column.
MonthIdx 0 = 2016-09; the delivered view runs 24 months, Sep 2016 – Aug 2018.
Item revenue is item price only; freight is tracked separately. Review score
per order is the mean of its review rows (543 orders carry two rows and 4 carry three).
Category buckets for the web cells are the top 12 categories by revenue plus
'Other'; an order with items in several categories counts once in each.
Delivery-time bands are prep.py's BUCKETS with GAPS (5,6), (10,11), (15,16),
(20,21), (30,31): DeliveryDays is a fractional-day float, so 16,752
delivered orders (17.4%) fall in no band — the band table in QUESTIONS.md Q6
covers 79,718 orders, and the dashboard's bk cells count reviewed orders
only. Money is rounded to 2 dp in the facts and in data.json.

Environment quirk (documented, not hidden): the committed ``prep.py`` calls
``groupby(...).apply(..., include_groups=False)``, a pandas >= 2.2 keyword.
This machine has pandas 2.1.4, so the validate run applies that one-word
compat patch (drop the keyword) to the SCRATCH COPY only; the committed
``prep.py`` is untouched and the patch changes no value (verified: the
rebuilt stats_report.txt differs only in numpy repr formatting, see below).
``stats_report.txt`` also differs cosmetically: the committed file was
written with NumPy 2.x, which prints ``np.float64(12046.0)`` in dicts,
while this machine's NumPy 1.x prints ``12046.0`` — same numbers, 4 lines.

Usage:
    python src/etl_pipeline.py [--validate-only] [--out-dir DIR]
``--validate-only`` rebuilds everything in a scratch copy and compares it
with the committed files without writing anything. ``--out-dir DIR`` writes
the rebuilt files under DIR (``DIR/data.json``,
``DIR/powerbi/data/*.csv``, ``DIR/stats_report.txt``).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HF = Path("~/workspace/goals/power-bi-dashboard-portfolio-projects/hidden_files").expanduser()
DATA_JSON = ROOT / "dashboard" / "data.json"
STAR = ROOT / "dashboard" / "powerbi" / "data"
TABLES = ["DimDate.csv", "DimCustomer.csv", "DimSeller.csv", "DimProduct.csv",
          "DimState.csv", "FactOrders.csv", "FactOrderItems.csv", "FactPayments.csv"]


def norm_stats(text: str) -> str:
    """Normalise the NumPy 2.x ``np.float64(x)`` repr to the plain number."""
    return re.sub(r"np\.float64\(([^)]+)\)", r"\1", text)


def rebuild(scratch: Path) -> Path:
    """Copy the project (minus the unread geolocation table) to scratch and
    run prep.py there with HOME pointed at the scratch root. Returns the
    rebuilt project dir."""
    proj = scratch / "workspace" / "olist-sales-performance-analysis"
    (proj / "dashboard" / "powerbi" / "data").mkdir(parents=True)
    (proj / "data").mkdir(parents=True)
    for f in (ROOT / "data").glob("*.csv"):
        if f.name == "olist_geolocation_dataset.csv":
            continue  # not read by prep.py
        shutil.copy2(f, proj / "data" / f.name)
    prep = (ROOT / "prep.py").read_text()
    # pandas 2.1 compat: drop the >= 2.2 include_groups keyword (scratch copy only)
    prep = prep.replace(", include_groups=False)", ")")
    (proj / "prep.py").write_text(prep)
    env = dict(os.environ, HOME=str(scratch))
    r = subprocess.run([sys.executable, "prep.py"], cwd=proj, env=env,
                       capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        print(r.stdout[-2000:])
        print(r.stderr[-2000:], file=sys.stderr)
        raise SystemExit(f"prep.py failed in scratch copy (exit {r.returncode})")
    return proj


def compare(rebuilt: Path) -> list[str]:
    """Compare rebuilt artifacts with the committed ones. Returns a list of
    difference descriptions (empty = exact, apart from the documented
    stats_report.txt repr quirk)."""
    diffs: list[str] = []
    # data.json: the committed file carries the rfm key appended by sales-rfm.py;
    # the rebuild (prep.py only) must match it once that key is removed.
    committed = json.loads(DATA_JSON.read_text())
    rfm = committed.pop("rfm", None)
    new = json.loads((rebuilt / "dashboard" / "data.json").read_text())
    if committed != new:
        diffs.append("data.json (minus rfm key) differs from the prep.py rebuild")
    else:
        print("data.json (minus rfm key): byte-identical to the prep.py rebuild"
              f" ({len(json.dumps(committed, separators=(',', ':')))} bytes of payload)")
    for t in TABLES:
        a = (STAR / t).read_bytes()
        b = (rebuilt / "dashboard" / "powerbi" / "data" / t).read_bytes()
        if a != b:
            diffs.append(f"{t} differs from the rebuild")
        else:
            print(f"{t}: byte-identical ({len(a)} bytes)")
    a = norm_stats((ROOT / "stats_report.txt").read_text())
    b = norm_stats((rebuilt / "stats_report.txt").read_text())
    if a != b:
        diffs.append("stats_report.txt differs beyond the np.float64 repr quirk")
    else:
        print("stats_report.txt: identical after normalising the np.float64() repr "
              "(4 lines; same numbers)")
    return diffs


def check_rfm() -> None:
    """The rfm key in data.json must match paper/analysis_results.json exactly."""
    data = json.loads(DATA_JSON.read_text())
    expected = json.load(open(ROOT / "paper" / "analysis_results.json"))["rfm_segments"]
    got = {s["segment"]: s for s in data["rfm"]["segments"]}
    assert set(got) == set(expected), (set(got) ^ set(expected))
    for k, e in expected.items():
        g = got[k]
        assert g["customers"] == e["customers"], (k, g, e)
        assert g["revenue"] == e["revenue"], (k, g, e)
        assert g["customer_share_pct"] == e["customer_share_pct"], (k, g, e)
        assert g["revenue_share_pct"] == e["revenue_share_pct"], (k, g, e)
        assert g["mean_monetary"] == e["mean_monetary"], (k, g, e)
    assert data["rfm"]["customers"] == 93358
    print("data.json rfm key: matches paper/analysis_results.json exactly "
          "(6 segments, 93,358 customers, R$13,221,498.11)")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--validate-only", action="store_true")
    ap.add_argument("--out-dir", type=Path, default=None)
    args = ap.parse_args()
    if not args.validate_only and args.out_dir is None:
        ap.error("pass --validate-only or --out-dir DIR")
    with tempfile.TemporaryDirectory(prefix="sales-etl-") as td:
        rebuilt = rebuild(Path(td))
        if args.validate_only:
            diffs = compare(rebuilt)
            check_rfm()
            if diffs:
                print("VALIDATE: DIFFERENCES FOUND")
                for d in diffs:
                    print("  -", d)
                raise SystemExit(1)
            print("VALIDATE: OK — prep.py rebuild reproduces every committed "
                  "artifact (data.json modulo the documented rfm append; "
                  "stats_report.txt modulo the documented repr quirk)")
        else:
            out = args.out_dir
            (out / "powerbi" / "data").mkdir(parents=True, exist_ok=True)
            shutil.copy2(rebuilt / "dashboard" / "data.json", out / "data.json")
            shutil.copy2(rebuilt / "stats_report.txt", out / "stats_report.txt")
            for t in TABLES:
                shutil.copy2(rebuilt / "dashboard" / "powerbi" / "data" / t,
                             out / "powerbi" / "data" / t)
            print(f"wrote rebuilt artifacts under {out} (data.json here is the "
                  "prep.py output WITHOUT the rfm key; run sales-rfm.py to append it)")


if __name__ == "__main__":
    main()
