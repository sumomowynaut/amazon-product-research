#!/usr/bin/env python3
"""把实测的 FBA 费用按重量分档，输出占比区间。

用途：报告里"FBA 占售价多少"必须按实测重量分档，不能用价格区间代替，
否则会掩盖"重量够了但价格不够，FBA 仍占 18%"这种情况。

用法：
    python fba_bands.py items.csv

CSV 列：asin,price,fba,weight_g
"""
import csv
import sys

BANDS = [(0, 50), (50, 120), (120, 175), (175, 220), (220, 10**6)]


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    rows = []
    with open(sys.argv[1], encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            price = float(r["price"])
            fba = float(r["fba"])
            w = float(r["weight_g"])
            if price > 0 and fba > 0:
                rows.append((r["asin"], price, fba, w, fba / price))
    if not rows:
        sys.exit("没有有效数据")

    print(f"{'重量档':<14}{'n':>4}{'FBA 区间':>14}{'FBA 占比区间':>16}{'售价区间':>16}")
    print("-" * 66)
    for lo, hi in BANDS:
        sub = [r for r in rows if lo <= r[3] < hi]
        if not sub:
            continue
        fba = [r[2] for r in sub]
        pct = [r[4] for r in sub]
        pr = [r[1] for r in sub]
        label = f"{lo}-{hi}g" if hi < 10**6 else f"{lo}g+"
        print(f"{label:<14}{len(sub):>4}"
              f"{f'${min(fba):.2f}-{max(fba):.2f}':>14}"
              f"{f'{min(pct):.0%}-{max(pct):.0%}':>16}"
              f"{f'${min(pr):.0f}-{max(pr):.0f}':>16}")

    print("\n提示项：FBA 占售价 >25%（需结合毛利和目标净利判断）：")
    bad = [r for r in rows if r[4] > 0.25]
    if bad:
        for asin, price, fba, w, pct in sorted(bad, key=lambda x: -x[4]):
            print(f"  {asin:<14} ${price:>7.2f} {w:>5.0f}g  FBA ${fba:>5.2f}  {pct:.0%}")
    else:
        print("  无")


if __name__ == "__main__":
    main()

