#!/usr/bin/env python3
"""12 个月现金流情景测算：一个成本基准，全部由公式算出，不做倒挤。

销量和广告率由调用者提供，脚本不从市场数据预测销量。

用法：
    python forecast.py --price 64.99 --purchase 16 --fba 4.63 \
        --weight-g 190 --dims 9.9x9.1x3.9 --ret 0.04 \
        --units 25,30,35,60,70,80,100,110,115,130,120,125 \
        --ad-rate 0.28,0.25,0.22,0.20,0.19,0.18,0.17,0.16,0.15,0.14,0.14,0.13 \
        --one-off 3000 --inventory 4800

脚本校验年度收入、广告费和净贡献的汇总。未在 12 个月内回本是测算结果，
不是算术错误。
"""
import argparse
import math
import sys


def unit_cost(price, purchase, fba, referral, duty, freight, pack,
              storage, promo, other, ret):
    return (purchase + purchase * duty + pack + freight + price * referral + fba
            + price * storage + price * promo
            + ret * (price * referral + fba + freight * 2 + purchase * 0.5)
            + 0.40 + price * other)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--price", type=float, required=True)
    p.add_argument("--purchase", type=float, required=True)
    p.add_argument("--fba", type=float, required=True)
    p.add_argument("--units", required=True, help="12 个月销量，逗号分隔")
    p.add_argument("--ad-rate", required=True, help="12 个月广告占销售额比例")
    p.add_argument("--referral", type=float, default=0.15)
    p.add_argument("--duty", type=float, default=0.10)
    p.add_argument("--weight-g", type=float, required=True,
                   help="包装重量，用于推导头程与包装费")
    p.add_argument("--dims", default="",
                   help="包装尺寸 长x宽x高，单位 cm；用于推算计费重")
    p.add_argument("--freight", type=float, default=None,
                   help="头程，默认按重量推导：0.45 + 2.20×kg")
    p.add_argument("--pack", type=float, default=None,
                   help="包装，默认按重量推导：0.40 + 0.55×kg")
    p.add_argument("--storage", type=float, default=0.03)
    p.add_argument("--promo", type=float, default=0.02)
    p.add_argument("--other", type=float, default=0.059)
    p.add_argument("--ret", type=float, required=True,
                   help="退货率：优先填实测值；无数据时显式填入保守假设")
    p.add_argument("--one-off", type=float, default=3000.0,
                   help="一次性投入，用于算回本月份")
    p.add_argument("--inventory", type=float, default=0.0,
                   help="首批备货占款，可选")
    a = p.parse_args()

    numeric_values = (a.price, a.purchase, a.fba, a.referral, a.duty, a.weight_g,
                      a.storage, a.promo, a.other, a.ret, a.one_off, a.inventory)
    if not all(math.isfinite(value) for value in numeric_values):
        p.error("所有数值参数都必须是有限数字")
    if a.freight is not None and not math.isfinite(a.freight):
        p.error("freight 必须是有限数字")
    if a.pack is not None and not math.isfinite(a.pack):
        p.error("pack 必须是有限数字")
    if a.price <= 0:
        p.error("price 必须大于 0")
    if a.purchase < 0 or a.fba < 0 or a.weight_g <= 0:
        p.error("purchase、fba 不能为负，weight-g 必须大于 0")
    if not 0 <= a.ret <= 1 or not 0 <= a.referral <= 1:
        p.error("ret 和 referral 必须在 0 到 1 之间")
    if any(rate < 0 for rate in (a.duty, a.storage, a.promo, a.other)):
        p.error("duty、storage、promo 和 other 不能为负")
    if a.freight is not None and a.freight < 0:
        p.error("freight 不能为负")
    if a.pack is not None and a.pack < 0:
        p.error("pack 不能为负")
    if a.one_off < 0 or a.inventory < 0:
        p.error("one-off 和 inventory 不能为负")

    try:
        dims = [float(x) for x in a.dims.lower().split("x")] if a.dims else None
    except ValueError:
        p.error("dims 格式应为 长x宽x高，例如 9.9x9.1x3.9")
    if dims and (len(dims) != 3 or any(not math.isfinite(x) or x <= 0 for x in dims)):
        p.error("dims 必须是三个大于 0 的尺寸")

    volume_kg = dims[0] * dims[1] * dims[2] / 6000.0 if dims else 0.0
    kg = max(a.weight_g / 1000.0, volume_kg, 0.05)
    if a.freight is None:
        a.freight = 0.45 + 2.20 * kg
    if a.pack is None:
        a.pack = 0.40 + 0.55 * kg
    print(f"计费重 {kg:.2f}kg -> 头程 ${a.freight:.2f} / 包装 ${a.pack:.2f}")

    try:
        units = [int(x) for x in a.units.split(",")]
        ads = [float(x) for x in a.ad_rate.split(",")]
    except ValueError:
        p.error("units 必须是整数列表，ad-rate 必须是数字列表，均用逗号分隔")
    if len(units) != 12 or len(ads) != 12:
        p.error("units 和 ad-rate 都必须各有 12 个数")
    if any(u < 0 for u in units) or any(not math.isfinite(rate) or rate < 0 for rate in ads):
        p.error("units 和 ad-rate 不能有负数或非有限数")

    if sum(units) == 0:
        sys.exit("12 个月销量合计为 0，无法计算")
    base_cost = unit_cost(a.price, a.purchase, a.fba, a.referral, a.duty,
                          a.freight, a.pack, a.storage, a.promo, a.other, a.ret)
    unit_net = a.price - base_cost
    print(f"单件成本 ${base_cost:.2f}  单件净利 ${unit_net:.2f}  "
          f"净利率 {unit_net/a.price:.1%}（已扣佣金/FBA/头程/包装/退货，未扣广告）\n")

    print(f"{'月':>3}{'销量':>7}{'销售额':>10}{'广告':>8}{'净贡献':>10}{'累计':>10}")
    tot_u = tot_r = tot_ad = tot_net = 0.0
    cum = 0.0
    payback = 0 if a.one_off == 0 else None
    for i, (u, adr) in enumerate(zip(units, ads), 1):
        rev = u * a.price
        ad = rev * adr
        net = u * unit_net - ad
        cum += net
        tot_u += u; tot_r += rev; tot_ad += ad; tot_net += net
        if payback is None and cum >= a.one_off:
            payback = i
        print(f"{i:>3}{u:>7}{rev:>10,.0f}{ad:>8,.0f}{net:>10,.0f}{cum:>10,.0f}")
    print(f"{'合':>3}{tot_u:>7.0f}{tot_r:>10,.0f}{tot_ad:>8,.0f}{tot_net:>10,.0f}")

    print("\n=== 三项汇总校验 ===")
    ok = True
    # 用年度输入重算，再与逐月汇总比较。
    expected_revenue = sum(units) * a.price
    d = abs(tot_r - expected_revenue) / max(abs(expected_revenue), 1)
    print(f"1) 月销售额合计 vs 年销量×售价 : {tot_r:,.0f} vs {expected_revenue:,.0f} "
          f"({d:.2%}) {'OK' if d < 0.01 else 'FAIL'}")
    ok &= d < 0.01
    expected_ads = sum(u * a.price * rate for u, rate in zip(units, ads))
    d2 = abs(tot_ad - expected_ads)
    print(f"2) 月广告费合计 vs 年度广告公式 : {tot_ad:,.0f} vs {expected_ads:,.0f} "
          f"{'OK' if d2 < 1 else 'FAIL'}")
    ok &= d2 < 1
    expected_net = sum(units) * unit_net - expected_ads
    d3 = abs(tot_net - expected_net)
    print(f"3) 月净贡献合计 vs 年度净贡献公式: {tot_net:,.0f} vs {expected_net:,.0f} "
          f"{'OK' if d3 < 1 else 'FAIL'}")
    ok &= d3 < 1

    if payback is None:
        print(f"回本月份：12 个月内未回本（一次性投入 ${a.one_off:,.0f}）")
    else:
        print(f"回本月份：第 {payback} 月（一次性投入 ${a.one_off:,.0f}）")
    print(f"\nTACOS {tot_ad/tot_r:.1%}  平均单件净利 ${tot_net/tot_u:.2f}")
    if a.inventory:
        total_out = a.one_off + a.inventory
        pb2 = 0 if total_out == 0 else next((i for i in range(1, 13) if sum(
            units[j] * unit_net - units[j] * a.price * ads[j] for j in range(i)) >= total_out), None)
        if pb2 is None:
            print(f"含备货占款 ${a.inventory:,.0f}：12 个月内未回本")
        else:
            print(f"含备货占款 ${a.inventory:,.0f} 的回本月份: 第 {pb2} 月")

    if not ok:
        sys.exit("\n对账未通过，不要交付")


if __name__ == "__main__":
    main()

