# MCP 调用清单：哪个功能取哪个字段

本文档列出当前工作流常用的工具、参数和字段路径。不同服务版本可能存在差异，调用前请以实际工具说明为准。

> 工具名以实测环境为准（`xydc-mcp__*` / `tool4seller-mcp__*` / `sellersprite-mcp__*`）。换了服务商，按"取什么字段"这一列去找对应能力即可。

---

## 0. 能力 → 工具映射总表

| 要什么数据 | 调哪个工具 | 关键参数 |
|---|---|---|
| 类目节点 + 规模 + 趋势 | `xydc-mcp__search_market_insight_categories` | `query`, `cycleFilter` |
| 类目下商品 Top N | `xydc-mcp__search_products` | `filters.categoryIds`, `pageSize` |
| 单 ASIN 的 FBA / 重量 / 文案 | `xydc-mcp__get_asin_info` | `asins[]` |
| 类目级候选关键词 | `xydc-mcp__find_keyword_opportunities` | `country`, `filters.categoryIds`, `cycleFilter` |
| 相关关键词 + CPC + 转化率 | `xydc-mcp__find_related_keywords` | `keyword`, `cycleFilter` |
| ABA 官方周报 | `tool4seller-mcp__query_aba_search_terms` | `mode=EXACT`, `searchTerms[]` |
| 真实类目树 | `sellersprite-mcp__category_stats_list` | `departmentKeyword` |
| **退货率 / 搜索购买比** | `sellersprite-mcp__category_demand_report` | `categoryId`, `days` |
| **差评（VOC）** | `sellersprite-mcp__asin_review_list` | `asin`, `star=[1,2]` |
| **广告流量结构** | `xydc-mcp__get_asin_keywords` | `asin`, `sort_field=advertisingTraffic` |

---

## 1. 类目底座

```python
search_market_insight_categories(
    country="US",
    query="<类目名>",
    cycleFilter={"cycle": "monthly", "startDate": "<上月01>"},
    page=1, pageSize=3,
)
```

**取 `data.list[0]`，字段路径**：

| 字段路径 | 含义 | 用在哪 |
|---|---|---|
| `categoryId` | 类目 ID（后续调用主键） | 全部 |
| `categoryName.original` | 类目名 | 报告标题 |
| `sales.value` | 月销量 | 市场规模 |
| `salesRevenue.value` | 月销售额 | 市场规模 |
| `sales.yoy.rate` / `sales.mom.rate` | 同比 / 环比 | 趋势 |
| `activePrimaryAsinCount` | 活跃父 ASIN 数 | 竞争密度 |
| `primaryAsinCount` | 总 Listing 数 | 竞争密度 |
| `newProduct.primaryAsinCount.value` / `.ratio` | 平台口径新品数 / 占比 | 进入性 |
| `newProduct.sales.ratio` | 新品销量占比 | 进入性 |
| `newProduct.salesRevenue.value` | 新品销售额 | 进入性 |
| `salesTrend.trends[]` | 月度序列 | 趋势 + 季节性 |
| `salesTrend.trends[].localDate` | 月份 `YYYY-MM-01` | x 轴 |
| `salesTrend.trends[].sales.value` | 该月销量 | y 轴 |
| `salesTrend.trends[].sales.yoy.rate` | 该月同比 | 增速 |
| `seasonType` | 季节性标记 | 备货 |
| `siblingList[]` | 同级类目 | 结构对比 |
| `path[]` | 上级路径 | 结构对比 |

**数据范围**：`salesTrend` 当前提供销量趋势，不包含销售额趋势。缺少历史销售额时，在报告中注明该数据缺口。

---

## 2. 商品明细（竞争格局 + 价格带）

```python
search_products(
    country="US",
    filters={"categoryIds": ["<categoryId>"]},
    cycleFilter={"period": "last30days"},
    page=1, pageSize=50,     # 可先取 50 个；后续按实际样本覆盖率决定是否翻页
)
```

**每个 item 取**：

| 字段 | 含义 | 用在哪 |
|---|---|---|
| `primaryAsin` | ASIN | 主键 |
| `brand` | 品牌 | 集中度、新品来源 |
| `priceDistribution.value` | 当前售价 | 价格带 |
| `sales.value` | 月销量 | 集中度、价格带 |
| `salesRevenue.value` | 月销售额 | 价格带 |
| `ratings` | 评分数 | 评论墙 |
| `stars` | 星级 | 质量 |
| `streetDate` | 上架日期 | 新品判断 |
| `fulfillmentType` | FBA/FBM | 配送结构 |
| `internalCategoryTree` | **真实亚马逊类目节点** | 交叉验证 |

建议计算样本覆盖率 = `sum(sales.value) / 类目月销量`，并在报告中标注；覆盖率低于 80% 时说明其对代表性的影响。

---

## 3. 单 ASIN FBA 费用和包装信息

```python
get_asin_info(asins=["<asin1>", "<asin2>", ...], country="US")
```

**每个 entity 取**：

| 字段 | 含义 | 注意 |
|---|---|---|
| `fbaFee` | **FBA 费用** | 优先使用对应 ASIN 的费用数据；无法取得时注明估算口径 |
| `weight.package` | 包装重量，如 `"70 g"` | 使用 package 层级，不使用 product 重量 |
| `size.package` | 包装尺寸，如 `"10.1 x 8.7 x 2.0 cm"` | 算体积重用 |
| `price` | 售价 | 可能为空，空了用 `priceDistribution.value` |
| `referralFeeRatio` | **佣金率** | 珠宝是 0.2，别默认 0.15 |
| `title` | 标题 | 文案分档 |
| `bulletPoint[]` | 五点描述 | 文案分档 |
| `ratings` / `stars` | 评分 | 质量 |

**解析要点**：

```python
import re
def parse_g(w):                       # "70 g" / "1.2 kg"
    m = re.match(r"([\d.]+)\s*(kg|g)", w, re.I)
    return float(m.group(1)) * (1000 if m.group(2).lower() == "kg" else 1)

def parse_cm(d):                      # "10.1 x 8.7 x 2.0 cm"
    return [float(x) for x in re.findall(r"[\d.]+", d)[:3]]
```

---

## 4. 关键词（需求端）

### 4.1 类目级发现（适用时）

部分西柚 MCP 版本提供 `find_keyword_opportunities`，可按类目和指标从关键词库发现候选词，不需要先提供种子词：

```python
find_keyword_opportunities(
    country="US",
    cycleFilter={"cycle": "weekly"},
    filters={"categoryIds": ["<categoryId>"]},
    orders=[{"field": "weeklySearchVolume", "direction": "desc"}],
    page=1, pageSize=50,
)
```

若当前服务没有此工具，可从用户提供的种子词或手工导出的关键词表开始，再调用相关词扩展。`query_aba_search_terms` 需要传入已知搜索词，适用于查询和交叉核对，不用于枚举全站关键词。

### 4.2 种子词扩展

```python
find_related_keywords(
    keyword="<主词>", country="US",
    cycleFilter={"period": "last7days"},
    pageSize=50,
)
```

**每个 item 取 `searchTermInfo`**：

| 字段路径 | 含义 |
|---|---|
| `abaReport.weeklySearchVolume` | 周搜索量（**用这个排序**） |
| `abaReport.searchFrequencyRank` | ABA 排名 |
| `abaReport.clickShare` / `conversionShare` | 点击 / 转化集中度 |
| `abaReport.topAsins.asins[]` | 点击前三的 ASIN |
| `cpc.value` | 实际 CPC |
| `cpc.maxSuggestedBid` / `minSuggestedBid` | 建议出价区间 |
| `adjustedClickConversionRate` | 点击转化率 |
| `competitiveDifficulty.value` | 竞争度 0–100 |
| `organicRotationRate.value` | 自然位滚动率（>1.5 = 位置能抢） |
| `searchTermZh` | 中文译名 |

可按 `weeklySearchVolume` 降序查看前 10–15 个相关词，并检查它们与目标产品的相关性。

---

## 5. ABA 官方口径（已知词交叉验证）

```python
query_aba_search_terms(
    marketplaceId="ATVPDKIKX0DER",     # US
    mode="EXACT",
    searchTerms=["<词1>", "<词2>"],
)
```

**取 `items[].report`**：

| 字段 | 含义 |
|---|---|
| `searchVolume` | 周搜索量 |
| `searchFrequencyRank` | ABA 排名 |
| `totalClickShare` / `totalConversionShare` | Top3 集中度（百分数，0–100） |
| `competingListingCount` | 竞争 Listing 数 |
| `supplyDemandRatio` | 供需比 |
| `topClickedProducts[]` | 点击前三 |

`items[].recentTrend.points[]` 是近 13 周，可算趋势。

**口径说明**：不同工具对同一周、同一关键词的搜索量估值可能不同（样本中曾观察到约 6% 差异）。为保持可比性，选择一个主来源，并在表下注明工具和周次；若并列展示多个来源，分开标注，不直接计算倍数。

---

## 6. 真实类目树（结构判断）

先用 `get_asin_info` 的 `internalCategoryTree.path[]` 拿到真实节点，再用卖家精灵查同级：

```python
category_stats_list(
    marketplace="US",
    categoryId="1",                    # 顶级，配合关键词搜索
    departmentKeyword="<类目关键词>",
    dataRange="LAST_30_DAYS",
)
```

**每个 item 取**：

| 字段 | 含义 |
|---|---|
| `nodeLabelPath` | 真实类目路径 |
| `totalSales` / `totalRevenue` | 类目总量 |
| `avgPrice` / `avgProfit` | 均价 / 平均利润 |
| `newRatio` / `newSalesRatio` | 新品占比 |
| `top3BrandCrn` / `top10ProductCrn` | 集中度 |

**用途**：回答"这个细分在上级类目占多少、同级替代品在涨还是跌"。

---

## 7. 调用顺序与缓存

```
1. 类目底座        → 拿 categoryId
2. 商品明细 ×3页   → 拿 ASIN 列表
3. get_asin_info   → 拿 FBA/重量/文案（可批量，一次 12–20 个）
4. 关键词          → 独立，可与 3 并行
5. ABA             → 独立
6. 真实类目树      → 可选
```

**调用频率**：连续调用同一服务时可适当间隔，降低遇到限流的概率。批量取 ASIN 详情时可按服务限制分批处理。

**落盘**：每一步的原始返回都存成 JSON（`raw/` 目录），后面所有计算都从 JSON 重算，方便校验和复现。

