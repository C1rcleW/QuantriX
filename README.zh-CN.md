<p align="right">
  <a href="README.md"><img src="https://img.shields.io/badge/English-README-1f6feb?style=for-the-badge" alt="English"></a>
  <a href="README.zh-CN.md"><img src="https://img.shields.io/badge/%E4%B8%AD%E6%96%87-README-d73a49?style=for-the-badge" alt="中文"></a>
</p>

# Quantrix v0.2.0

**面向社会科学研究的定量分析平台**

[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/)
[![License: AGPL v3](https://img.shields.io/badge/License-AGPL_v3-blue.svg)](https://www.gnu.org/licenses/agpl-3.0)
[![CI](https://github.com/C1rcleW/QuantriX/actions/workflows/ci.yml/badge.svg)](https://github.com/C1rcleW/QuantriX/actions/workflows/ci.yml)
[![Status](https://img.shields.io/badge/status-pre--alpha-orange)]()

Quantrix 把一份数据集变成一次有引导的分析：导入数据、选择研究目标和变量、运行统计方法、检查假设、阅读结果解读，并生成报告。核心分析是确定性的，不依赖 LLM。

> 预发布阶段。主要分析流程端到端可用；GUI 功能可用，但仍较粗糙。

<p align="center">
  <img src="docs/screenshots/analysis.png" alt="Quantrix 分析工作区：研究规划器、安全检查、结果表与图表" width="820">
</p>

---

## 能做什么

- 导入 CSV、TSV、TXT 和 SPSS SAV/ZSAV 文件。
- 自动识别变量类型、缺失值和基本分布。
- 两种提问方式：**引导模式**（选择目标 + 下拉框选择变量）或 **自由文本**（基于关键词的问题解析）。
- 运行 16 种统计方法，并在浏览器中绘制对应图表（含 KDE 密度曲线与 95% 置信带）。
- 执行前进行统计假设检查：error 会阻断分析，warning 会提示给研究者。
- 为每种方法生成基于模板的结果解读；报告由服务端基于重新执行的分析与安全提示构建（Markdown/HTML）。
- 在溯源图中记录导入与分析步骤，并导出可复现的 Python/R/SPSS 代码。
- 通过共享的 SPI 注册表支持插件扩展方法、解读模板、安全规则、数据读取器与导出器。

## 截图

| 数据工作区 | 报告标签页 |
|---|---|
| <img src="docs/screenshots/data.png" alt="数据标签页：变量卡片与数据预览表" width="420"> | <img src="docs/screenshots/report.png" alt="报告标签页：服务端生成的 Markdown 预览与下载按钮" width="420"> |

顶部大图为分析工作区，显示引导式规划器、安全检查、单因素方差分析的结果表、解读与图表。

## 两种分析模式

**引导模式（推荐）**——四种研究目标：

| 目标 | 示例 |
|---|---|
| 描述 | 概括一个变量的分布 |
| 比较组间差异 | 比较连续变量在不同组之间的差异 |
| 查找关联 | 衡量两个变量之间的关系 |
| 预测 | 用一个或多个预测变量建模结果 |

**自由文本模式**——输入“教育程度是否影响收入？”这类问题。解析基于关键词；复杂设计建议使用引导模式。

如果统计上合适的方法尚未实现，规划器会明确说明，并给出当前可用的替代方法，而不是静默返回空结果。

## 统计方法

| 方法 | 用途 | 图表 |
|---|---|---|
| 描述统计 | 均值、标准差、中位数、四分位数、偏度 | 直方图 + KDE 密度曲线 |
| 频次分析 | 分类变量的频数与百分比 | 柱状图 |
| 独立样本 t 检验 | Student t 检验（合并方差），两组比较 | 箱线图 + 分组柱状图 |
| Welch t 检验 | 方差不齐时的两组比较 | 箱线图 + 分组柱状图 |
| 配对样本 t 检验 | 配对样本与差值均值 | 差值直方图 |
| 单因素方差分析 | 三组及以上连续结果比较，输出 η² | 箱线图 + 分组柱状图 |
| Eta-Squared (η²) | 连续结果 × 分组变量的效应量 | 箱线图 |
| Tukey HSD | 事后两两比较 | 箱线图 |
| Mann-Whitney U | 两组非参数比较 | 箱线图 |
| Kruskal-Wallis H | 三组及以上非参数比较 | 箱线图 |
| Pearson 相关 | 两个连续变量的线性关联 | 散点图 + 拟合线 |
| Spearman 相关 | 单调关联 | 散点图 |
| 卡方检验 | 分类变量之间的关联（主口径未校正 Pearson，2×2 另报 Yates） | 分组柱状图 |
| 交叉表 | 列联表计数 | 分组柱状图 |
| 线性回归 | 连续结果，支持多预测变量与分类预测变量 | 散点/置信带、箱线图或拟合值-观察值图 |
| 二元 Logistic 回归 | 二分类结果（OR、伪 R²、似然比检验） | — |

在 SPSS/R 与库默认值不一致处，口径向 SPSS/R 对齐：偏差校正偏度/峰度（G1/G2）、线性插值四分位数，以及以未校正 Pearson 卡方为主、2×2 另报 Yates 连续性校正。

## 安全、解释与报告

- 分析前运行 6 项检查：变量类型匹配、样本量、正态性（偏度/峰度启发式）、方差齐性（标准差比值启发式）、离群值（IQR）和多重比较提醒。
- 方法元数据（所需变量类型、显示名、导出支持）在方法 descriptor 中声明一次，同时驱动安全检查、规划与导出。
- 安全 error 会阻断执行；warning 仅作提示。
- 16 种方法均有确定性的模板化解读。
- 报告由服务端重新执行所选分析并附带安全提示后构建，API 不接受客户端传入的报告数字；Markdown 与 HTML 输出均对表格与元数据做转义。
- Report 标签页可预览生成的 Markdown，并支持下载 Markdown 或打开 HTML。

## 代码导出与溯源

- 导入与已执行分析记录在可复现 DAG 中；导出可按单个数据集限定范围。
- Python 导出覆盖全部 16 种方法；R 导出覆盖独立样本 t 检验、单因素方差分析、Pearson 相关、卡方与线性回归；SPSS 语法在此基础上增加描述统计与频次分析。没有导出实现的方法会明确标注 not supported，而不是生成看似可运行的伪代码。
- 导出的脚本会加载原始数据文件，并与引擎口径一致（Student t、未校正卡方主检验、完整案例分析、分类预测变量哑变量编码）。

## 插件

通过 `quantrix.spi` 的 entry-point 组扩展能力：`quantrix.methods`、`quantrix.templates`、`quantrix.safety_rules`、`quantrix.readers`、`quantrix.exporters`。每个 entry point 指向一个零参可调用对象，通过 SPI 注册能力；内置能力走同一注册路径。插件只需依赖 `quantrix.spi`（以及 `quantrix.core` 数据类型）——仓库内附带示例插件与端到端加载测试。

## 当前限制

- 自由文本解析基于关键词；复杂问题请使用引导模式。
- 多分类与有序 Logistic 回归尚未实现；规划器会在相关场景说明。
- R/SPSS 代码导出仅覆盖部分方法；其余方法目前只有 Python 导出。
- SPSS 值标签已加载，但结果表和图表当前仍显示原始数值。
- 报告仅覆盖当前一次分析（APA 格式）；尚不支持多分析汇总和图表嵌入。
- GUI 尚未提供溯源图和代码导出入口；相关能力可通过 API 使用。
- 引导界面选择一个自变量；多自变量回归可通过 API 使用。
- 数据集保存在当前服务进程的内存中；暂无用户账户或多用户支持。
- 核心分析是确定性的，不包含 LLM 或 agent 层。
- 暂不支持暗色模式、移动端布局或桌面打包。

---

## 快速开始

### 环境要求

- Python 3.12+
- Node.js 18+（前端）

### 后端

```bash
git clone https://github.com/C1rcleW/QuantriX.git
cd QuantriX/python

pip install -e ".[dev,stats]"
python -m uvicorn quantrix.server.app:app --host 127.0.0.1 --port 8532
```

### 前端

```bash
cd QuantriX/frontend
npm install
npm run dev
```

打开 `http://127.0.0.1:5173`。API 文档位于 `http://127.0.0.1:8532/docs`。

运行后端测试：

```bash
cd QuantriX/python
pytest
```

### 使用步骤

1. 打开 **Data** 标签页，导入 CSV 或 SAV 文件。
2. 打开 **Analysis**，选择引导模式或自由文本，并选择研究目标与变量。
3. 点击推荐的方法，执行安全检查和统计分析。
4. 查看结果表、图表和警告；可选点击 **Explain Results** 获取文字解读。
5. 点击 **Report** 由服务端生成报告；在 **Report** 标签页预览、下载 Markdown 或打开 HTML。

---

## API

后端提供一组精简的 HTTP API，完整 schema 见 `/docs`。

- `POST /api/data/import` — 上传 CSV/SAV 文件。
- `GET /api/data/{id}`、`/variables`、`/profile`、`/table` — 查看数据集。
- `POST /api/analysis/plan`、`/plan-structured` — 获取方法推荐。
- `POST /api/analysis/execute` — 通过安全门禁后执行分析，返回结果、图表与 `safety_report`。
- `POST /api/safety/check` — 查看假设检查与警告。
- `POST /api/chat/interpret` — 生成模板化解读。
- `POST /api/report/generate` — 依据 `dataset_id`、`method_name` 与变量在服务端构建报告。
- `GET /api/dag`、`POST /api/dag/export` — 查看溯源并导出 Python/R/SPSS 代码（可用 `dataset_id` 限定范围）。

---

## 设计原则

- **统计优先**——方法基于 Polars、SciPy、statsmodels 计算，结果是确定性的，可与 SPSS/R 对照验证。
- **模板优先于 LLM**——解读来自显式模板，而不是生成式文本。
- **默认可溯源**——导入与分析步骤会被记录；内置可复现代码导出。
- **一份契约、一条注册路径**——跨层契约集中在 `quantrix.spi`；内置能力与插件通过同一组 SPI 入口注册。

---

## 许可证

GNU Affero General Public License v3.0 — 见 [LICENSE](./LICENSE)。

## 引用

```bibtex
@software{quantrix2026,
  author = {Quantrix Contributors},
  title = {Quantrix: A Quantitative Research Platform for the Social Sciences},
  year = {2026},
  version = {0.2.0},
  url = {https://github.com/C1rcleW/QuantriX}
}
```

<p align="right"><a href="README.md">English version →</a></p>
