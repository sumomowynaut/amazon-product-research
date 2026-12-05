#!/usr/bin/env python3
"""季节性指数：必须去趋势，否则增长期品类会算错。

用法：
    python seasonality.py data.csv

CSV 两列：month,sales
    month 形如 2024-01，sales 为月销量。

输出对比"错误方法"和"去趋势方法"，并指出哪个方法可信。
"""
import csv
import sys


def ma12(vals, i):
    """12 个月中心移动平均，端点半权（2x12）。"""
    if i - 6 < 0 or i + 6 >= len(vals):
        return None
    w = vals[i - 6:i + 7]
    return (0.5 * w[0] + sum(w[1:-1]) + 0.5 * w[-1]) / 12


def load(path):
    rows = []
    with open(path, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            m = r["month"].strip()
            rows.append((m, float(r["sales"])))
    return rows


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    rows = load(sys.argv[1])
    months = [r[0] for r in rows]
    vals = [r[1] for r in rows]
    n = len(vals)
    print(f"{n} 个月：{months[0]} 至 {months[-1]}")
    if n < 24:
        print("警告：少于 24 个月，去趋势结果不可靠")

    # 方法一（错误）：当月均值 / 全期均值
    by_m = {}
    for m, v in rows:
        by_m.setdefault(int(m[5:7]), []).append(v)
    overall = sum(vals) / n
    wrong = {mo: sum(v) / len(v) / overall for mo, v in by_m.items()}

    # 方法二（正确）：12 个月中心移动平均去趋势
    ratios = {}
    for i, (m, v) in enumerate(rows):
        base = ma12(vals, i)
        if base:
            ratios.setdefault(int(m[5:7]), []).append(v / base)
    right = {mo: sum(rs) / len(rs) for mo, rs in ratios.items()}

    print(f"\n{'月':>4}{'错误方法':>10}{'去趋势':>10}{'差':>8}")
    for mo in range(1, 13):
        w = wrong.get(mo, 0)
        r = right.get(mo, 0)
        print(f"{mo:>4}{w:>10.3f}{r:>10.3f}{w - r:>+8.3f}")

    peak = max(right, key=right.get)
    trough = min(right, key=right.get)
    print(f"\n去趋势结论：旺季 {peak} 月（{right[peak]:.2f}），"
          f"淡季 {trough} 月（{right[trough]:.2f}）")
    print(f"错误方法会得出：旺季 {max(wrong, key=wrong.get)} 月，"
          f"淡季 {min(wrong, key=wrong.get)} 月")
    if max(wrong, key=wrong.get) != peak or min(wrong, key=wrong.get) != trough:
        print(">>> 两种方法结论不同，必须用去趋势结果")


if __name__ == "__main__":
    main()
