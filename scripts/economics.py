#!/usr/bin/env python3
"""零成本下限 / 工厂价上限 / 定价阶梯。

用法：
    python economics.py --price 64.99 --fba 4.63 --weight-g 190 \
        --dims 9.9x9.1x3.9 --referral 0.20 --ret 0.04 --ad 0.10

输出：在给定售价和实测 FBA 下，达到目标净利所需的最高工厂价，
以及各价位对应的工厂价上限表。
"""
import argparse
import math

TARGET = 0.15
FREIGHT_PER_KG = 2.20
FREIGHT_BASE = 0.45
PACK_PER_KG = 0.55
PACK_BASE = 0.40
STORAGE = 0.03
PROMO = 0.02
OTHER = 0.004 + 0.008 + 0.035 + 0.012
FIXED = 0.40


def billable_kg(weight_g, dims):
    """FBA 按 max(实重, 体积重) 计费，体积重 = 长x宽x高/6000。"""
    vol = (dims[0] * dims[1] * dims[2]) / 6000.0 if dims else 0.0
    return max(weight_g / 1000.0, vol, 0.05)


def variable_rate(ad, ret, referral):
    return (referral + STORAGE + ad + PROMO + OTHER + ret * referral)


def unit_cost(price, fba, freight, pack, purchase, ad, ret, referral, duty):
    return (purchase + purchase * duty + pack + freight + price * referral + fba
            + price * STORAGE + price * ad + price * PROMO
            + ret * (price * referral + fba + freight * 2 + purchase * 0.5)
            + FIXED + price * OTHER)


def margin(price, fba, kg, purchase, ad, ret, referral, duty):
    freight = FREIGHT_BASE + FREIGHT_PER_KG * kg
    pack = PACK_BASE + PACK_PER_KG * kg
    c = unit_cost(price, fba, freight, pack, purchase, ad, ret, referral, duty)
    return (price - c) / price, price - c


def max_purchase(price, fba, kg, ad, ret, referral, duty, target=TARGET):
    lo, hi = 0.0, price
    for _ in range(80):
        mid = (lo + hi) / 2
        if margin(price, fba, kg, mid, ad, ret, referral, duty)[0] >= target:
            lo = mid
        else:
            hi = mid
    return lo


def zero_cost_floor(fba, kg, ad, ret, referral, target=TARGET):
    freight = FREIGHT_BASE + FREIGHT_PER_KG * kg
    pack = PACK_BASE + PACK_PER_KG * kg
    # 退货时去程+回程都要运费
    fixed = fba + freight + pack + FIXED + ret * (fba + freight * 2)
    denominator = 1 - target - variable_rate(ad, ret, referral)
    if denominator <= 0:
        return None
    return fixed / denominator


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--price", type=float, required=True)
    p.add_argument("--fba", type=float, required=True, help="实测 FBA 费用")
    p.add_argument("--weight-g", type=float, required=True)
    p.add_argument("--dims", default="", help="包装尺寸 长x宽x高，单位 cm")
    p.add_argument("--referral", type=float, default=0.15,
                   help="佣金率，珠宝用 0.20")
    p.add_argument("--ad", type=float, required=True,
                   help="广告占销售额比例：冷启动 0.25-0.28，成熟期 0.12-0.15")
    p.add_argument("--ret", type=float, required=True,
                   help="退货率，必须实测（类目需求报告 returnRatio），无数据用 0.08")
    p.add_argument("--duty", type=float, default=0.10)
    p.add_argument("--target", type=float, default=TARGET)
    a = p.parse_args()

    numeric_values = (a.price, a.fba, a.weight_g, a.referral, a.ad, a.ret, a.duty, a.target)
    if not all(math.isfinite(value) for value in numeric_values):
        p.error("所有数值参数都必须是有限数字")
    if a.price <= 0 or a.fba < 0 or a.weight_g <= 0:
        p.error("price、weight-g 必须大于 0，fba 不能为负")
    if not 0 <= a.ret <= 1 or not 0 <= a.referral <= 1:
        p.error("ret 和 referral 必须在 0 到 1 之间")
    if a.ad < 0 or a.duty < 0 or not 0 <= a.target < 1:
        p.error("ad、duty 不能为负；target 必须在 0 到 1 之间")
    try:
        dims = [float(x) for x in a.dims.lower().split("x")] if a.dims else None
    except ValueError:
        p.error("dims 格式应为 长x宽x高，例如 9.9x9.1x3.9")
    if dims and (len(dims) != 3 or any(not math.isfinite(x) or x <= 0 for x in dims)):
        p.error("dims 必须是三个大于 0 的尺寸")
    kg = billable_kg(a.weight_g, dims)

    print(f"实重 {a.weight_g:.0f}g  体积重 "
          f"{(dims[0]*dims[1]*dims[2]/6000 if dims else 0):.2f}kg  "
          f"计费重 {kg:.2f}kg")
    print(f"售价 ${a.price:.2f}  FBA ${a.fba:.2f}  佣金 {a.referral:.0%}  "
          f"目标净利 {a.target:.0%}\n")

    floor = zero_cost_floor(a.fba, kg, a.ad, a.ret, a.referral, a.target)
    cap = max_purchase(a.price, a.fba, kg, a.ad, a.ret, a.referral, a.duty, a.target)
    mg, net = margin(a.price, a.fba, kg, cap, a.ad, a.ret, a.referral, a.duty)

    if floor is None:
        print("零成本下限：无有限解（目标净利与变动费用率已耗尽销售额）")
    else:
        if floor > a.price * 3 or floor <= 0:
            print(f"警告：零成本下限 ${floor:.2f} 异常，检查输入")
        print(f"零成本下限（采购成本按 $0 估算时达到目标净利率的最低售价）: ${floor:.2f}")
        print(f"  -> 当前售价 ${a.price:.2f} "
              f"{'达到下限' if a.price >= floor else '低于下限；当前假设下未达目标净利率'}")
    if cap <= 0:
        print(f"工厂价上限为负（${cap:.2f}）；当前售价和费用假设下，即使采购成本为零也未达目标净利率")
    else:
        print(f"工厂价上限（{a.target:.0%} 净利下）: ${cap:.2f}  "
              f"净利 ${net:.2f}  净利率 {mg:.1%}")

    print("\n定价阶梯：")
    print(f"{'售价':>9}{'工厂价上限':>12}{'占售价':>9}{'净利':>9}{'净利率':>8}")
    base = a.price
    for mult in (0.6, 0.75, 0.9, 1.0, 1.15, 1.35):
        px = round(base * mult, 2)
        c = max_purchase(px, a.fba, kg, a.ad, a.ret, a.referral, a.duty, a.target)
        m, n = margin(px, a.fba, kg, c, a.ad, a.ret, a.referral, a.duty)
        print(f"{px:>9.2f}{c:>12.2f}{c/px:>8.0%}{n:>9.2f}{m:>7.1%}")

    print("\n提示：若工厂价上限低于可获得的报价，可重新评估售价、规格或成本假设。")


if __name__ == "__main__":
    main()

