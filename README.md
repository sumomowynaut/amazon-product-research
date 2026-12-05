# Amazon 选品方法论

> **这是一个 AI Agent Skill**，不是软件、不是脚本工具集。
> 把它放进 AI 的 skill 目录，AI 就会在做选品调研时自动读取并遵循这套方法。

Amazon 选品调研流程：市场判断 → 竞争分析 → 需求验证 → 经济性验证，最后出完整调研报告。

## 两个文件，两个读者

| 文件 | 写给谁看 | 作用 |
|---|---|---|
| [`README.md`](README.md) | 人 | 说明这是什么、怎么装、怎么用、包含什么 |
| [`SKILL.md`](SKILL.md) | AI | 真正被加载的方法论本体，含流程、判定门槛、MCP 调用清单、报告结构 |

装好之后你不会「运行」这个仓库，而是在对话里说一句"帮我分析一下这个类目"，AI 自己去读 [`SKILL.md`](SKILL.md) 和 [`references/`](references/)，按里面的步骤取数、算账、写报告。[`scripts/`](scripts/) 是给 AI 调用的算账工具，你也可以手动跑。

## 这是什么

一个 **skill** 就是一份写给 AI 看的指令文档（Markdown）。AI（Codex / Claude Code / Cursor 等支持 Skills 格式的客户端）读到它之后，就会按里面的流程、公式、检查清单来做事，不需要你每次重复交代。

放进目录 → AI 自动识别 → 你说"帮我看看这个类目"，它就按这套方法跑。

**和普通脚本的区别**：

| | 普通脚本 | 这个 skill |
|---|---|---|
| 怎么用 | 命令行调参数 | 自然语言对话 |
| 谁执行 | 你自己敲命令 | AI 按文档流程执行 |
| 包含什么 | 只有代码 | 方法论 + 4 个辅助脚本 + 8 份参考文档 |

## 怎么装

### 方式一：clone 到 skill 目录

```bash
# Codex
git clone https://github.com/sumomowynaut/amazon-product-research.git \
  ~/.agents/skills/amazon-product-research

# Claude Code
git clone https://github.com/sumomowynaut/amazon-product-research.git \
  ~/.claude/skills/amazon-product-research

# Cursor / 其他支持 Skills 的客户端
git clone https://github.com/sumomowynaut/amazon-product-research.git \
  <你的 skills 目录>/amazon-product-research
```

### 方式二：手动下载

下载本仓库 ZIP，解压后把整个文件夹放到 skills 目录下，确保 [`SKILL.md`](SKILL.md) 在文件夹根层。

```
<skills 目录>/
└── amazon-product-research/
    ├── SKILL.md          ← 必须有，AI 靠这个识别
    ├── references/
    └── scripts/
```

### 装完怎么用

直接在对话里问，不用记命令：

```
帮我分析一下铜手链这个类目，美国站
```

```
这个品能不能做？我算下来工厂价要 $25
```

```
帮我出一份完整的选品报告
```

AI 会自动读取 [`SKILL.md`](SKILL.md)，按四段式流程走，需要时调用 [`scripts/`](scripts/) 里的脚本算账。

## 项目简介

基于 **西柚（xydc-mcp）**、**Tool4Seller**、**卖家精灵（sellersprite-mcp）** 三个 MCP 服务，配套 4 个本地算账脚本，覆盖选品调研全流程。

| 阶段 | 能力 |
|---|---|
| **市场判断** | 类目筛选（两级漏斗）、市场容量、34 个月趋势、季节性去趋势 |
| **竞争分析** | CR3/5/10、品牌份额、评论墙、价格带、竞品矩阵、交叉分析找空白 |
| **需求验证** | ABA 关键词排序、趋势方向、VOC 差评维度归类 |
| **经济性验证** | 零成本下限、工厂价上限、定价阶梯、12 个月预测与回本 |
| **落地执行** | 合规分档、广告结构、库存补货、专利检索清单 |

## 依赖的 MCP 服务

| 服务 | 提供什么 | 关键工具 |
|---|---|---|
| **西柚** `xydc-mcp` | 类目规模与趋势、商品明细、**单 ASIN 实测 FBA 与重量**、相关关键词 | `search_market_insight_categories`<br>`search_products`<br>`get_asin_info`<br>`find_related_keywords`<br>`get_asin_keywords` |
| **Tool4Seller** | Amazon Brand Analytics 官方周报 | `query_aba_search_terms` |
| **卖家精灵** `sellersprite-mcp` | 真实类目树、类目需求报告（退货率）、**ASIN 差评** | `category_stats_list`<br>`category_demand_report`<br>`asin_review_list` |

**不可替代的三项**：

- 逐 ASIN 的 `fbaFee` + 包装重量 → 只有西柚 `get_asin_info`，缺了利润全是估算
- ASIN 差评原文 → 只有卖家精灵 `asin_review_list`，缺了做不了 VOC
- 真实类目树 → 只有卖家精灵，缺了分不清自建细分与真实节点

没有这些服务也能用——把数据手工导出成 CSV/JSON，按 [`references/mcp-calls.md`](references/mcp-calls.md) 的字段路径对应即可。

## 快速开始

### 1. 算一个 SKU 能不能做

```bash
python scripts/economics.py \
  --price 64.99 --fba 4.63 --weight-g 190 \
  --dims 9.9x9.1x3.9 --referral 0.20 --ret 0.04 --ad 0.10
```

```
零成本下限（工厂白送才成立的最低价）: $15.37
工厂价上限（15% 净利下）: $19.18  净利 $9.75  净利率 15.0%
```

含义：**工厂价必须谈到 $19.18 以下**，否则 $64.99 这个价位做不到 15% 净利。

### 2. 做 12 个月预测

```bash
python scripts/forecast.py \
  --price 64.99 --purchase 16 --fba 4.63 --referral 0.20 --weight-g 190 \
  --units 25,30,35,60,70,80,100,110,115,130,120,125 \
  --ad-rate 0.28,0.25,0.22,0.20,0.19,0.18,0.17,0.16,0.15,0.14,0.14,0.13 \
  --one-off 3000
```

脚本自动做三项对账，任何一项不过就报错退出。

### 3. 算季节性

```bash
python scripts/seasonality.py monthly-sales.csv
```

CSV 两列：`month,sales`，month 形如 `2024-01`。脚本同时输出去趋势和未去趋势两种结果，结论不同会警告。

### 4. FBA 费用分档

```bash
python scripts/fba_bands.py items.csv
```

CSV 四列：`asin,price,fba,weight_g`。自动标出 FBA 占比 >25% 的 SKU。

## 目录

**根目录**

| 文件 | 说明 |
|---|---|
| [`SKILL.md`](SKILL.md) | 主方法论：四段式流程 + 20 个阶段，AI 加载的就是这个 |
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
| [`scripts/forecast.py`](scripts/forecast.py) | 12 个月财务预测（自带三项对账） |
| [`scripts/seasonality.py`](scripts/seasonality.py) | 季节性指数（去趋势） |
| [`scripts/fba_bands.py`](scripts/fba_bands.py) | FBA 费用按重量分档 |

## 核心方法

### 零成本下限

假设工厂白送，这个售价能不能算出目标净利。算不出，这个价格带就是死的。

### 工厂价上限

目标净利下，工厂价必须压到多少。这是拿去和工厂谈的硬指标。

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

同样卖 $16：70g 手链（$241/kg）过线，1.8kg 收纳盒（$9/kg）差 $6.8。密度差 26 倍，结论就反过来。

### 季节性必须去趋势

增长期品类用「当月均值÷全期均值」会算出错误的季节形状，导致备货错位两个月。用 12 个月中心移动平均。

### 财务表只能有一个成本基准

同一份报告混用两个工厂价，会导致净贡献、回本月份、启动资金三处全错。

## 适用范围

**适合**：单类目深度调研、判断某个品能不能做、给投资决策做依据

**不适合**：多类目海选、Listing 撰写、广告投放优化、供应链谈判

## 已知局限

- 经验阈值（如价值密度分档）来自饰品品类实测，其他品类需验证
- 退货率需要类目需求报告支持，深层细分节点可能无数据
- 专利检索只提供检查清单，不代替专业法律意见

## License

[MIT](LICENSE)
