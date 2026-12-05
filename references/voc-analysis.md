# VOC 差评分析：按维度归类，不要按 ASIN

## 为什么必须按维度

按 ASIN 组织差评，你只能看到"这个链接有什么问题"。
按维度归类，你才能看到"**这个品类的普遍痛点**"——这才是产品改进的方向。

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

**结论直接指向产品设计**：41% + 23% = 64% 的差评都在说"这不是真铜 / 会变绿"。
那产品方案就很清楚——**必须解决纯度和氧化问题**，而不是去卷磁石数量。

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

**取 2–3 个头部链接**，覆盖不同价位（低价 + 高价），这样能看出"高价是否解决了低价的问题"。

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

不要凭空想维度，先读 20 条差评，归纳出 5–8 个维度，再给每个维度配关键词：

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

**未归类超过 15% 就必须回去补词表**，否则统计有偏。

### 4. 权重修正（重要）

单纯数次数会低估"高赞差评"的影响。加一列有用票：

| 维度 | 次数 | 占比 | 有用票合计 |
|---|---|---|---|
| 氧化变绿 | 28 | 41% | 214 |
| 材质造假 | 16 | 23% | 156 |

**有用票高的维度 = 更多消费者认同 = 优先级更高。**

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

## 从 VOC 到产品决策

| VOC 结论 | 产品动作 | 文案动作 |
|---|---|---|
| 氧化变绿 41% | 改材质/加防氧化层；或**正面解释 patina 是纯铜特征** | 五点里主动说明"会自然氧化，可用柠檬+盐还原" |
| 材质造假 23% | **必须出第三方检测报告**，敢写 99.9% | 主图放检测报告截图 |
| 表扣松脱 13% | 换更结实的表扣，做 500 次开合测试 | 强调"加强表扣 + 免费补件" |
| 尺寸困难 10% | 多尺寸变体 + 送调节工具 | 首图标注可调范围 |

**注意**：VOC 里"无效果/功效 12%"这类差评，**不能靠产品解决**（磁疗本身无科学依据），只能靠文案规避——不要承诺疗效。
