# Changelog

本文件记录 Quantrix 的阶段性变更。版本号遵循语义化版本；在 1.0 之前 API 与功能仍可能调整。

## v0.2.0 — 2026-12-31

从预发布原型到具备契约层、服务层与插件能力的分析平台。核心统计行为保持确定性。

### 新增能力

- **新增 6 种统计方法**（共 16 种）：Welch t 检验、配对样本 t 检验、Eta-Squared（η²）、Tukey HSD 事后比较、交叉表（Crosstabulation）、二元 Logistic 回归。单因素方差分析现在同时输出 η²；规划器已可推荐这些新方法。
- **插件体系**：`quantrix.spi` 提供统一注册表与 entry-point 发现（`quantrix.methods` / `quantrix.templates` / `quantrix.safety_rules` / `quantrix.readers` / `quantrix.exporters`）。内置能力与第三方插件走同一条注册路径；插件只需依赖 `quantrix.spi` 与 `quantrix.core`。仓库附带示例插件与隔离进程的端到端测试。
- **服务端报告生成**：报告由服务端基于数据集、重新执行的分析与安全报告构建，不再接受客户端传入的数字或章节；HTML 与 Markdown 表格/元数据统一转义；Report 标签页支持 Markdown 预览、下载与 HTML 打开。
- **会话隔离与服务层**：`SessionState` 挂在 FastAPI 应用上（数据集、导入节点、DAG），移除模块级全局状态；导入/数据集/规划/安全/分析/报告/溯源服务就位，路由变为薄层并统一响应模型与领域异常映射（400/404/409/422/500）。
- **前端体验**：支持 AbortController 与请求世代号，避免慢响应覆盖新结果；解析 422 校验错误数组；移除所有 `as any` 类型断言；渲染直方图 KDE 密度曲线与回归 95% 置信带；散点图坐标轴改为数值轴。
- **前端工程门禁**：新增 ESLint flat config（含 `no-explicit-any` 与 react-hooks 规则）、`npm run lint` 脚本并接入 CI。
- **可复现导出增强**：DAG 导出支持按 `dataset_id` 限定范围；Python 导出覆盖全部 16 种方法，R 覆盖 5 种、SPSS 覆盖 7 种，其余方法明确标注 not supported。

### 统计口径修正

- 偏度/峰度改为偏差校正的 G1/G2（与 SPSS/R、`scipy bias=False` 一致）；四分位数统一线性插值，描述统计与箱线图共用同一实现。
- 卡方检验以未校正 Pearson 为主口径，2×2 时另报 Yates 校正；Cramér's V 基于未校正 χ²；交叉表行/列顺序确定化，分组柱状图与表格对齐。
- 独立样本 t 检验明确为 Student t（合并方差）；新增重复预测变量校验、`cohens_d` 退化样本保护。
- 线性回归/Logistic 回归采用完整案例分析，分类预测变量哑变量编码并在导出代码中保持一致。

### 数据导入与安全

- CSV 采用全量 schema 推断并在失败时降级为全字符串列，解决第 100 行后文本导致整表导入失败的问题；null token 覆盖小写 `nan`/`null` 等；无穷值归一为缺失。
- SAV 以 `user_missing=True` 读取并正确解析缺失值区间（dict 形式），回填 `missing_definition` 并屏蔽缺失码。
- 缺失机制判定改为按变量自身缺失率；安全规则改为只读，按有效样本计数并排除空分组键；规则异常消息脱敏。
- API 暴露面收紧：上传大小上限 50 MB、CORS 白名单、内部异常信息不外泄；方法级错误返回 422/500 且不再写入 DAG。

### 架构与工程

- 新增 `quantrix.spi` 契约层：`AnalysisResult`、`ChartSpec`、`SafetyWarning`/`SafetyReport`、溯源模型、协议、`MethodDescriptor`（含显示名、变量类型约束与是否需要自变量）与 `MethodCatalog`；删除 `core/protocol.py` 与 `core/provenance.py` 的重复定义。
- 统计方法拆分为具名模块（`stats/<family>/<method>.py`），覆盖率不再遗漏统计引擎；覆盖率门槛 `fail_under = 88` 生效。
- `viz` 拆为纯渲染库，图表组装上移到 `app` 层；`stats → viz` 与 `planner → stats.registry` 的跨层耦合从架构白名单清零。
- 新增架构守卫测试：跨层导入边界、单契约唯一定义、方法表面完整性（descriptor / 模板 / 类型规则 / 导出声明 / golden）。
- 测试从 269 条增至 348 条，覆盖率 92.6%；golden 快照覆盖方法、安全、导出、报告与 API 流程。
- README 拆分为中英文两版并更新至当前功能，新增界面截图（`docs/screenshots/`）。

### 已知限制

- 多分类 Logistic 与有序 Logistic 尚未实现，规划器会给出说明与替代建议。
- R/SPSS 代码导出仅覆盖部分方法；其余方法目前仅支持 Python 导出。
- SPSS 值标签已加载但未应用到结果表/图表。
- 报告仅覆盖当前一次分析（APA 格式），不支持多分析汇总或图表嵌入。
- GUI 尚未暴露溯源图与代码导出入口（API 可用）；引导界面仅选择一个自变量，多自变量回归通过 API 使用。
- 数据集保存在当前服务进程内存中，无用户账户或持久化；无 LLM 或 agent 层；无暗色模式、移动端布局或桌面打包。
- Agent 外部插件保持最低优先级，未包含在本版本中。

## v0.1.0 — 初始预发布

- CSV/TSV/TXT 与 SPSS SAV/ZSAV 导入、变量类型/缺失推断。
- 10 种统计方法、6 条安全规则、模板化结果解读、Markdown/HTML 报告与 Python/R/SPSS 代码导出雏形。
- React + TypeScript 前端（数据/分析/报告三个工作区）与 FastAPI 后端。
