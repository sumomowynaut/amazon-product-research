# VOC 差评分析：按痛点维度整理

## 分析思路

按 ASIN 查看有助于了解单个商品的问题；按痛点维度整理，则便于观察多个商品中重复出现的反馈。两种视角可结合使用。

实测案例（某饰品品类，69 条 1–2 星差评，2 个头部链接）：

> **一条差评可能同时命中多个维度，所以次数合计（84）大于样本数（69），占比合计大于 100%。**
> 看的是**相对排序**，不是加总。

| 维度 | 次数 | 占比（占 69 条样本） |
|---|---|---|
| 氧化变绿/变色 | 28 | **41%** |
| 材质造假/镀层 | 16 | **23%** |
| 表扣/链节松脱 | 9 | 13% |
| 做工/划痕 | 9 | 13% |
| 无效果/功效 | 8 | 12% |
| 尺寸/调节困难 | 7 | 10% |
| 皮肤过敏 | 4 | 6% |
| 售后 | 3 | 4% |

在这组样本中，41% + 23% 的评论涉及氧化或材质问题。可将材质和氧化列为后续访谈、样品测试或供应链核实的优先方向；不宜只凭这组评论推断整个品类。

---

## 操作步骤

### 1. 抓差评

```
asin_review_list(
    asin="<头部 ASIN>",
    marketplace="US",
    star=[1, 2],            # 只看 1-2 星
    sort="HELPFUL_DESC",    # 按"有用"排序，优先看高赞
    limit=50,
)
```

可选取 2–3 个不同价位的头部链接进行比较，观察不同价格段的反馈差异。样本范围较小时，应将结论表述为初步发现。

返回字段：

| 字段 | 用途 |
|---|---|
| `reviews[].title` / `content` | 归类依据 |
| `reviews[].star` | 星级 |
| `reviews[].helpful` | 有用票数，**权重更高** |
| `reviews[].skus` | 哪个变体出问题（颜色/尺寸） |
| `reviews[].purchased` | 是否真实购买（过滤水军） |
| `totalStoredReviewCount` | 总评论数，算占比用 |

### 2. 建维度词表

可先阅读一组差评，归纳常见维度，再为每个维度整理关键词。例如：

```python
RULES = {
    "材质造假/镀层": ["not real copper", "copper plated", "fake", "brass", "zinc", "coating", "peel"],
    "氧化变绿/变色": ["green", "tarnish", "discolor", "black", "patina", "oxidiz", "fade"],
    "皮肤过敏": ["rash", "itch", "irritat", "hives", "allerg"],
    "表扣/链节松脱": ["latch", "clasp", "pin", "fall out", "broke", "come open"],
    "尺寸/调节困难": ["too small", "too big", "hard to bend", "doesn't fit", "tight"],
    "无效果/功效": ["no benefit", "didn't work", "no relief", "ineffective"],
    "做工/划痕": ["scratch", "finish", "poor quality", "cheap", "junk"],
    "售后": ["customer service", "no response", "runaround", "return fee"],
}
```

### 3. 归类并统计

```python
stat = {k: 0 for k in RULES}
unmatched = []
for r in reviews:
    text = (r["title"] + " " + r["content"]).lower()
    hit = False
    for dim, kws in RULES.items():
        if any(k in text for k in kws):
            stat[dim] += 1
            hit = True
    if not hit:
        unmatched.append(r["title"])

total = len(reviews)
for dim, n in sorted(stat.items(), key=lambda x: -x[1]):
    print(f"{dim}\t{n}\t{n/total:.0%}")
print(f"未归类 {len(unmatched)} 条 —— 超过 15% 说明词表要补")
```

若未归类比例较高，可检查样本和词表是否覆盖主要表达；自动归类结果建议抽样人工复核。

### 4. 补充有用票信息

提及次数不能反映评论获得的有用票，可增加一列辅助参考：

| 维度 | 次数 | 占比 | 有用票合计 |
|---|---|---|---|
| 氧化变绿 | 28 | 41% | 214 |
| 材质造假 | 16 | 23% | 156 |

有用票较高可作为关注信号；它不等同于总体消费者偏好，需结合评论数量、商品和时间范围解读。

### 5. 输出到报告

| 字段 | 内容 |
|---|---|
| `dimension` | 维度名 |
| `pain_point` | 具体痛点 |
| `frequency` | 提及次数 |
| `percentage` | 占比 |
| `helpful_votes` | 有用票合计 |
| `affected_brands` | 涉及品牌 |
| `product_solution` | 产品上怎么改 |
| `listing_solution` | 文案/图片怎么改 |

---

## 将 VOC 用于产品讨论

| VOC 结论 | 产品动作 | 文案动作 |
|---|---|---|
| 氧化变绿 41% | 核实材质与表面处理；评估防氧化方案 | 依据材料和测试结果撰写使用说明 |
| 材质相关 23% | 核实供应商材料信息；需要时安排检测 | 仅使用检测或供应链文件支持的材质描述 |
| 表扣松脱 13% | 检查结构设计，可制定耐久测试 | 说明经过验证的结构或测试结果 |
| 尺寸困难 10% | 评估增加尺寸选项或调节工具 | 标注实测尺寸和适配范围 |

涉及功效的评论应与产品设计和文案分别评估。产品主张需要有适当证据支持，并符合销售市场的适用规则；不宜仅靠改写文案来处理未经证实的功效问题。

