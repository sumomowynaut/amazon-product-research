# Amazon 美国站选品调研 Skill

这是一套面向 Amazon 美国站卖家的选品调研流程，帮助从候选发现、筛选和验证，收敛到一个有数据依据的建议商品规格与目标价格。它回答「下一步值得做哪个品」，而不只描述类目现状。

仓库包含 Agent 指令（`SKILL.md`）、取数和分析参考（`references/`）及 4 个本地计算脚本（`scripts/`）。在线取数依赖另行配置的 MCP 服务；本仓库不包含数据服务、账户凭证或供应商报价。没有 MCP 时，可导入手工整理的等价数据。

安装到支持 Agent Skills 的客户端后，客户端会把 Skill 的名称和描述提供给 Agent；Agent 根据请求决定是否加载完整指令。需要明确调用时，可在请求中写「使用 amazon-product-research skill」。

### 安装

将整个仓库放入客户端的 Skill 目录，保持 `SKILL.md`、`references/` 和 `scripts/` 同级：

```bash
# Codex 用户级 Skill
git clone https://github.com/sumomowynaut/amazon-product-research.git ~/.agents/skills/amazon-product-research

# Claude Code 用户级 Skill
git clone https://github.com/sumomowynaut/amazon-product-research.git ~/.claude/skills/amazon-product-research
```

其他客户端请使用其支持的 Agent Skills 目录。MCP 服务需在客户端中另行配置。

## 项目简介

Skill 按「找品 → 筛品 → 验品 → 定品」推进，收敛到一个有数据依据的建议商品方案。交付报告可包含候选来源、市场与竞争数据、VOC、合规和利润边界，以及 12 个月财务情景、广告和库存建议。

| 步骤 | 目标 | 主要工作 |
|---|---|---|
| **找品** | 建立候选池 | 从用户提供的产业带信息、种子词或类目范围出发发现候选；供应链能力需用户提供或后续核实 |
| **筛品** | 选出值得验证的候选 | 初筛门槛、价值密度、产业带匹配和五维排序 |
| **验品** | 判断候选是否成立 | 市场、竞争、ABA 需求、VOC、合规、实测 FBA 和利润边界 |
| **定品** | 形成商品方案 | 建议节点、规格、售价、差异点和工厂价上限；报价、样品和下单仍需另行确认 |

## 推荐的数据源

| 服务 | 提供什么 | 关键工具 |
|---|---|---|
| **西柚** `xydc-mcp` | 类目规模与趋势、商品明细、**单 ASIN 实测 FBA 与重量**、类目关键词机会和相关词 | `search_market_insight_categories`<br>`search_products`<br>`get_asin_info`<br>`find_keyword_opportunities`<br>`find_related_keywords`<br>`get_asin_keywords` |
| **Tool4Seller** | Amazon Brand Analytics 官方周报 | `query_aba_search_terms` |
| **卖家精灵** `sellersprite-mcp` | 真实类目树、类目需求报告（退货率）、**ASIN 差评** | `category_stats_list`<br>`category_demand_report`<br>`asin_review_list` |

关键判断需要以下数据能力：

- 单 ASIN 的 FBA 费用、包装重量和尺寸，用于成本测算
- ABA 搜索词及周度趋势，用于需求验证
- ASIN 差评和真实类目路径，用于 VOC 与节点核对

表中工具是当前推荐配置，不代表只有这些服务能提供相应数据。其他来源提供等价字段时也可使用；缺少关键数据时，应在报告中标出缺项和结论影响。没有 MCP 时，可按 [`references/mcp-calls.md`](references/mcp-calls.md) 整理手工导出的 CSV/JSON。

## 快速开始

以下价格、费用、退货率和销量都是演示输入；正式分析请替换为对应站点和商品的实测数据或明确标注的假设。

### 1. 测算一个产品方案的经济性

```bash
python scripts/economics.py \
  --price 64.99 --fba 4.63 --weight-g 190 \
  --dims 9.9x9.1x3.9 --referral 0.20 --ret 0.04 --ad 0.10
```

```
零成本下限（采购成本按 $0 估算时达到目标净利率的最低售价）: $15.37
工厂价上限（15% 净利下）: $19.18  净利 $9.75  净利率 15.0%
```

示例结果表示：按这组费用和 15% 目标净利率，采购成本上限约为 $19.18；正式报价还需核对规格、MOQ、包装和物流条件。

### 2. 做 12 个月财务情景测算

```bash
python scripts/forecast.py \
  --price 64.99 --purchase 16 --fba 4.63 --referral 0.20 --weight-g 190 \
  --dims 9.9x9.1x3.9 --ret 0.04 \
  --units 25,30,35,60,70,80,100,110,115,130,120,125 \
  --ad-rate 0.28,0.25,0.22,0.20,0.19,0.18,0.17,0.16,0.15,0.14,0.14,0.13 \
  --one-off 3000
```

`units` 和 `ad-rate` 是输入假设；脚本计算相应的现金流与回本月份，不会自动预测销量。退货率应使用实测值，缺数据时需显式填入报告采用的假设。脚本校验年度收入、广告费和净贡献汇总；12 个月内未回本会如实显示，不会当成算术错误。

### 3. 算季节性

```bash
python scripts/seasonality.py monthly-sales.csv
```

CSV 两列：`month,sales`，month 形如 `2024-01`，月份必须连续且不可重复。至少提供 24 个月，36 个月以上更适合判断重复季节性。脚本同时输出未去趋势和去趋势结果。

### 4. FBA 费用分档

```bash
python scripts/fba_bands.py items.csv
```

CSV 四列：`asin,price,fba,weight_g`。会提示 FBA 占售价 >25% 的商品，供进一步复核；不代表自动淘汰。

## 目录

**根目录**

| 文件 | 说明 |
|---|---|
| [`SKILL.md`](SKILL.md) | 主方法论：找品 → 筛品 → 验品 → 定品，28 个阶段 |
| [`README.md`](README.md) | 本文件 |
| [`LICENSE`](LICENSE) | MIT 许可证 |

**`references/` — 方法论细则**

| 文件 | 说明 |
|---|---|
| [`references/mcp-calls.md`](references/mcp-calls.md) | 哪个工具取哪个字段（精确到字段路径） |
| [`references/scoring.md`](references/scoring.md) | 五维评分 + 交叉分析 |
| [`references/voc-analysis.md`](references/voc-analysis.md) | 差评按维度归类 |
| [`references/competitor-matrix.md`](references/competitor-matrix.md) | 竞品对比矩阵（价格 × 属性） |
| [`references/advertising.md`](references/advertising.md) | 广告结构（类型比例 / 出价 / 否定词） |
| [`references/operations-risk.md`](references/operations-risk.md) | 退货率 / 库存周转 / 专利检索 |
| [`references/report-template.md`](references/report-template.md) | 十一节报告模板 |
| [`references/report-checklist.md`](references/report-checklist.md) | 交付前完整性检查表 |

**`scripts/` — 算账脚本**

| 脚本 | 说明 |
|---|---|
| [`scripts/economics.py`](scripts/economics.py) | 零成本下限 / 工厂价上限 / 定价阶梯 |
| [`scripts/forecast.py`](scripts/forecast.py) | 给定销量与广告率后的 12 个月现金流情景测算 |
| [`scripts/seasonality.py`](scripts/seasonality.py) | 季节性指数（去趋势） |
| [`scripts/fba_bands.py`](scripts/fba_bands.py) | FBA 费用按重量分档 |

## 核心方法

### 零成本下限

假设采购成本为零，估算当前售价是否仍能达到目标净利率。若不能，需调整售价或其他成本条件，再评估方案。

### 工厂价上限

在目标净利率和其他费用假设下，估算采购成本上限，可用于比较供应商报价；实际报价需按具体规格、MOQ、包装和物流复核。

### 价值密度

```
价值密度 = 客单价 ÷ 包装重量(kg)
```

| 密度 | 过零成本下限的比例 |
|---|---|
| $0–20/kg | 6% |
| $20–50/kg | 39% |
| $50–100/kg | 50% |
| $100–300/kg | 67% |

分档和案例来自饰品样本，用于说明物流重量会改变利润；它们不是所有类目的通用淘汰线。实际判断应结合包装尺寸、实测 FBA 费用和工厂报价复算。

### 季节性计算建议先去趋势

对增长期品类，直接用「当月均值÷全期均值」会把长期增长混入季节指数。`seasonality.py` 用 12 个月中心移动平均去趋势，并要求连续月份数据。

### 财务测算应统一成本基准

同一份报告应保持采购成本基准一致，否则净贡献、回本月份和启动资金之间可能无法对照。

## 适用范围

**适合**：单类目深度调研、判断某个品能不能做、给投资决策做依据

**不适合**：无边界的全市场扫描、Listing 撰写、广告账户操作、代发询价、供应链谈判和采购下单。报告可附用户自行核实供应链的问题清单；候选扫描需要给出产业带、关键词或类目范围，没有依据时不把点子写成已验证机会。

## 已知局限

- 经验阈值（如价值密度分档）来自饰品品类实测，其他品类需验证
- 初筛指标和五维评分属于参考值，应按站点、类目和样本覆盖率校准
- 财务脚本只计算给定销量、广告率和成本假设下的情景，不预测市场需求
- T0–T3 文案分档和专利清单是初步筛查材料，不替代当地合规审查或法律意见
- 退货率需要类目需求报告支持，深层细分节点可能无数据
- 专利检索只提供检查清单，不代替专业法律意见

## License

[MIT](LICENSE)

