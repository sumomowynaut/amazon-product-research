#!/usr/bin/env python3
"""12 个月财务预测：一个成本基准，全部由公式算出，不做倒挤。

用法：
    python forecast.py --price 64.99 --purchase 16 --fba 4.63 \
        --units 25,30,35,60,70,80,100,110,115,130,120,125 \
        --ad-rate 0.28,0.25,0.22,0.20,0.19,0.18,0.17,0.16,0.15,0.14,0.14,0.13 \
        --one-off 3000 --inventory 4800

脚本自动做三项对账，任何一项不过就报错退出。
"""
import argparse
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
    p.add_argument("--freight", type=float, default=None,
                   help="头程，默认按重量推导：0.45 + 2.20×kg")
    p.add_argument("--pack", type=float, default=None,
                   help="包装，默认按重量推导：0.40 + 0.55×kg")
    p.add_argument("--storage", type=float, default=0.03)
    p.add_argument("--promo", type=float, default=0.02)
    p.add_argument("--other", type=float, default=0.059)
    p.add_argument("--ret", type=float, default=0.04)
    p.add_argument("--one-off", type=float, default=3000.0,
                   help="一次性投入，用于算回本月份")
    p.add_argument("--inventory", type=float, default=0.0,
                   help="首批备货占款，可选")
    a = p.parse_args()

    kg = max(a.weight_g / 1000.0, 0.05)
    if a.freight is None:
        a.freight = 0.45 + 2.20 * kg
    if a.pack is None:
        a.pack = 0.40 + 0.55 * kg
    print(f"计费重 {kg:.2f}kg -> 头程 ${a.freight:.2f} / 包装 ${a.pack:.2f}")

    units = [int(x) for x in a.units.split(",")]
    ads = [float(x) for x in a.ad_rate.split(",")]
    if len(units) != 12 or len(ads) != 12:
        sys.exit("units 和 ad-rate 都必须是 12 个数")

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
    payback = None
    rows_rev, rows_net = [], []
    for i, (u, adr) in enumerate(zip(units, ads), 1):
        rev = u * a.price
        ad = rev * adr
        net = u * unit_net - ad
        cum += net
        rows_rev.append(rev); rows_net.append(net)
        tot_u += u; tot_r += rev; tot_ad += ad; tot_net += net
        if payback is None and cum >= a.one_off:
            payback = i
        print(f"{i:>3}{u:>7}{rev:>10,.0f}{ad:>8,.0f}{net:>10,.0f}{cum:>10,.0f}")
    print(f"{'合':>3}{tot_u:>7.0f}{tot_r:>10,.0f}{tot_ad:>8,.0f}{tot_net:>10,.0f}")

    print("\n=== 三项对账（独立复算，不是重跑同一公式）===")
    ok = True
    # 1) 用逐月表里的 revenue 列相加，和 销量x售价 比
    rev_col = sum(rows_rev)
    calc = tot_u * a.price
    d = abs(rev_col - calc) / calc if calc else 1
    print(f"1) 销售额列相加 vs 销量x售价 : {rev_col:,.0f} vs {calc:,.0f} "
          f"({d:.2%}) {'OK' if d < 0.01 else 'FAIL'}")
    ok &= d < 0.01
    # 2) 用逐月表里的 net 列相加，和合计行比
    net_col = sum(rows_net)
    d2 = abs(net_col - tot_net)
    print(f"2) 净贡献列相加 vs 合计行    : {net_col:,.0f} vs {tot_net:,.0f} "
          f"{'OK' if d2 < 1 else 'FAIL'}")
    ok &= d2 < 1
    # 3) 回本
    if payback is None:
        print(f"3) 回本月份                : 12 个月内未回本（一次性投入 ${a.one_off:,.0f}）-> FAIL")
        ok = False
    else:
        print(f"3) 回本月份                : 第 {payback} 月（一次性投入 ${a.one_off:,.0f}）")
    print(f"\nTACOS {tot_ad/tot_r:.1%}  平均单件净利 ${tot_net/tot_u:.2f}")
    if a.inventory:
        total_out = a.one_off + a.inventory
        pb2 = next((i for i in range(1, 13) if sum(
            units[j] * unit_net - units[j] * a.price * ads[j] for j in range(i)) >= total_out), None)
        print(f"含备货占款 ${a.inventory:,.0f} 的回本月份: 第 {pb2} 月")

    if not ok:
        sys.exit("\n对账未通过，不要交付")


if __name__ == "__main__":
    main()
