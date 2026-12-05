#!/usr/bin/env python3
"""季节性指数：必须去趋势，否则增长期品类会算错。

用法：
    python seasonality.py data.csv

CSV 两列：month,sales
    month 形如 2024-01，必须连续且不能重复；sales 为非负月销量。

至少需要 24 个月才能计算完整季节指数；36 个月以上更适合判断重复季节性。

输出对比"错误方法"和"去趋势方法"，并指出哪个方法可信。
"""
import csv
import math
import sys
from datetime import datetime


def ma12(vals, i):
    """12 个月中心移动平均，端点半权（2x12）。"""
    if i - 6 < 0 or i + 6 >= len(vals):
        return None
    w = vals[i - 6:i + 7]
    return (0.5 * w[0] + sum(w[1:-1]) + 0.5 * w[-1]) / 12


def load(path):
    rows = []
    with open(path, encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames or not {"month", "sales"}.issubset(reader.fieldnames):
            raise ValueError("CSV 必须包含 month,sales 两列")
        for row_number, r in enumerate(reader, start=2):
            m = (r.get("month") or "").strip()
            try:
                parsed = datetime.strptime(m, "%Y-%m")
                sales = float(r["sales"])
            except (TypeError, ValueError, KeyError) as exc:
                raise ValueError(f"第 {row_number} 行的 month 或 sales 无效") from exc
            if parsed.strftime("%Y-%m") != m:
                raise ValueError(f"第 {row_number} 行 month 格式应为 YYYY-MM")
            if not math.isfinite(sales) or sales < 0:
                raise ValueError(f"第 {row_number} 行 sales 必须是有限的非负数")
            month_index = parsed.year * 12 + parsed.month
            rows.append((month_index, m, sales))
    rows.sort(key=lambda item: item[0])
    for previous, current in zip(rows, rows[1:]):
        if current[0] == previous[0]:
            raise ValueError(f"月份重复：{current[1]}")
        if current[0] != previous[0] + 1:
            raise ValueError(f"月份不连续：{previous[1]} 后缺少月份")
    rows = [(month, sales) for _, month, sales in rows]
    return rows


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    try:
        rows = load(sys.argv[1])
    except (OSError, csv.Error, ValueError) as exc:
        sys.exit(f"无法读取季节性数据：{exc}")
    if not rows:
        sys.exit("CSV 中没有数据")
    months = [r[0] for r in rows]
    vals = [r[1] for r in rows]
    n = len(vals)
    print(f"{n} 个月：{months[0]} 至 {months[-1]}")
    if n < 24:
        sys.exit("至少需要 24 个连续月份，才能计算完整的 12 个月季节指数")
    if n < 36:
        print("警告：少于 36 个月，每个季节月份的去趋势样本较少")
    if sum(vals) <= 0:
        sys.exit("销量总和必须大于 0")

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
        if base is not None and base > 0:
            ratios.setdefault(int(m[5:7]), []).append(v / base)
    right = {mo: sum(rs) / len(rs) for mo, rs in ratios.items()}
    if set(right) != set(range(1, 13)):
        sys.exit("部分月份没有有效的去趋势样本，无法比较全年季节性")
    avg_index = sum(right.values()) / 12
    right = {mo: value / avg_index for mo, value in right.items()}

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

