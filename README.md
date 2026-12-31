<p align="right">
  <a href="README.md"><img src="https://img.shields.io/badge/English-README-1f6feb?style=for-the-badge" alt="English"></a>
  <a href="README.zh-CN.md"><img src="https://img.shields.io/badge/%E4%B8%AD%E6%96%87-README-d73a49?style=for-the-badge" alt="中文"></a>
</p>

# Quantrix v0.2.0

**A quantitative research platform for the social sciences**

[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/)
[![License: AGPL v3](https://img.shields.io/badge/License-AGPL_v3-blue.svg)](https://www.gnu.org/licenses/agpl-3.0)
[![CI](https://github.com/C1rcleW/QuantriX/actions/workflows/ci.yml/badge.svg)](https://github.com/C1rcleW/QuantriX/actions/workflows/ci.yml)
[![Status](https://img.shields.io/badge/status-pre--alpha-orange)]()

Quantrix turns a dataset into a guided analysis: import data, choose a research goal and variables, run a statistical method, check assumptions, read an interpretation, and generate a report. The core analysis is deterministic and does not require an LLM.

> Pre-alpha. The main analysis workflow works end-to-end; the GUI is functional but still rough.

<p align="center">
  <img src="docs/screenshots/analysis.png" alt="Quantrix analysis workspace: research planner, safety check, results, tables and charts" width="820">
</p>

---

## What it does

- Imports CSV, TSV, TXT, and SPSS SAV/ZSAV files.
- Detects variable types, missing values, and basic distributions.
- Supports two ways to ask a question: **Guided** (goal + variable dropdowns) or **Free Text** (keyword-based question parsing).
- Runs 16 statistical methods and renders the corresponding charts in the browser (including KDE density and 95% confidence bands).
- Checks statistical assumptions before execution. Errors block the analysis; warnings are shown to the user.
- Generates a template-based interpretation for every method, and builds Markdown/HTML reports server-side from the re-executed analysis and safety notes.
- Tracks imports and analyses in a provenance graph and exports reproducible Python/R/SPSS code.
- Supports plugins through a shared SPI registry for methods, interpretation templates, safety rules, readers, and exporters.

## Screenshots

| Data workspace | Report tab |
|---|---|
| <img src="docs/screenshots/data.png" alt="Data tab with variable cards and preview table" width="420"> | <img src="docs/screenshots/report.png" alt="Report tab with server-generated Markdown preview and download buttons" width="420"> |

The analysis workspace at the top shows the guided planner, safety check, results table, interpretation and charts for a one-way ANOVA.

## Analysis modes

**Guided (recommended)** — choose one of four goals:

| Goal | Example |
|---|---|
| Describe | Summarize the distribution of a variable |
| Compare Groups | Compare a continuous outcome across groups |
| Find Association | Measure the relationship between two variables |
| Predict | Model an outcome from one or more predictors |

**Free Text** — type a question such as “Does education affect income?”. The parser is keyword-based; Guided mode is more reliable for complex designs.

If a statistically appropriate method is not implemented, the planner shows an explicit note with the closest available alternatives instead of silently returning nothing.

## Statistical methods

| Method | Use | Chart |
|---|---|---|
| Descriptive Statistics | Mean, SD, median, quartiles, skewness | Histogram + KDE density |
| Frequency Analysis | Counts and percentages for categories | Bar chart |
| Independent Samples t-test | Student's t-test (pooled variance) for 2 groups | Box plot + grouped bar |
| Welch's t-test | Unequal-variance t-test for 2 groups | Box plot + grouped bar |
| Paired Samples t-test | Matched pairs, mean difference | Histogram of differences |
| One-Way ANOVA | Compare a continuous outcome across 3+ groups; reports η² | Box plot + grouped bar |
| Eta-Squared (η²) | Effect size for a continuous outcome by groups | Box plot |
| Tukey HSD | Post-hoc pairwise group comparisons | Box plot |
| Mann-Whitney U | Nonparametric comparison of 2 groups | Box plot |
| Kruskal-Wallis H | Nonparametric comparison of 3+ groups | Box plot |
| Pearson Correlation | Linear association between two continuous variables | Scatter + fitted line |
| Spearman Correlation | Monotonic association | Scatter |
| Chi-Square Test | Association between categorical variables (uncorrected Pearson, Yates reported for 2×2) | Grouped bar |
| Crosstabulation | Contingency table counts | Grouped bar |
| Linear Regression | Continuous outcome with multiple and categorical predictors | Scatter/CI, box, or fitted-vs-observed |
| Binary Logistic Regression | Binary outcome (odds ratios, pseudo R², likelihood-ratio test) | — |

Conventions follow SPSS/R where they differ from library defaults: bias-corrected skewness/kurtosis (G1/G2), linear-interpolation quartiles, and an uncorrected Pearson chi-square as the headline statistic with a separate Yates row for 2×2 tables.

## Safety, interpretation, and reporting

- Six checks run before an analysis: variable-type compatibility, sample size, normality (skewness/kurtosis heuristic), homogeneity of variance (SD ratio heuristic), outliers (IQR), and multiple-comparison reminders.
- Method metadata (required variable types, display name, export support) is declared once in the method descriptor and drives safety checks, planning, and export.
- Safety errors block execution; warnings are advisory.
- Interpretations are generated from deterministic templates for all 16 methods.
- Reports are built server-side by re-executing the selected analysis against the stored dataset and attaching the safety notes; the API does not accept client-supplied report numbers. Markdown and HTML output are escaped for tables and metadata.
- The Report tab previews the generated Markdown and offers Markdown download and HTML preview.

## Code export and provenance

- Imports and executed analyses are recorded in a reproducibility DAG; exports can be scoped to a single dataset.
- Python export covers all 16 methods. R export covers the Student t-test, one-way ANOVA, Pearson correlation, chi-square, and linear regression. SPSS syntax covers those plus descriptives and frequencies. Methods without an exporter are marked explicitly as not supported instead of emitting runnable-looking placeholders.
- Exported scripts load the original data file and mirror the engine's conventions (Student t, uncorrected chi-square principal test, complete-case analysis, dummy coding for categorical predictors).

## Plugins

Capabilities extend through `quantrix.spi` entry-point groups: `quantrix.methods`, `quantrix.templates`, `quantrix.safety_rules`, `quantrix.readers`, and `quantrix.exporters`. Each entry point resolves to a zero-argument callable that registers capabilities through the SPI; built-ins use the same registration path. A plugin only needs `quantrix.spi` (and `quantrix.core` data types) — the repository includes a sample plugin and an end-to-end loading test.

## Current limitations

- Free-text parsing is keyword-based; use Guided mode for complex questions.
- Multinomial logistic regression and ordinal logistic regression are not implemented; the planner explains these gaps when relevant.
- R/SPSS code export covers a subset of methods; the remaining methods are only available in Python export.
- SPSS value labels are loaded, but result tables and charts currently show raw values.
- Reports cover the current analysis only (APA format); there is no multi-analysis document or chart embedding.
- The GUI does not yet expose the provenance graph or code export; these are available through the API.
- The guided UI selects one independent variable; multiple-predictor regression is available through the API.
- Datasets are held in memory for the current server process; there are no user accounts or multi-user support.
- The core is deterministic and does not include an LLM or agent layer.
- No dark mode, mobile layout, or desktop packaging.

---

## Quick Start

### Prerequisites

- Python 3.12+
- Node.js 18+ (for the frontend)

### Backend

```bash
git clone https://github.com/C1rcleW/QuantriX.git
cd QuantriX/python

pip install -e ".[dev,stats]"
python -m uvicorn quantrix.server.app:app --host 127.0.0.1 --port 8532
```

### Frontend

```bash
cd QuantriX/frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173` in a browser. API documentation is available at `http://127.0.0.1:8532/docs`.

Run the backend test suite with:

```bash
cd QuantriX/python
pytest
```

### How to use

1. Open the **Data** tab and import a CSV or SAV file.
2. Open **Analysis**, choose Guided or Free Text, and select a goal and variables.
3. Click a recommended method to run the safety check and analysis.
4. Review the tables, charts, and warnings. Optionally click **Explain Results** for a written interpretation.
5. Click **Report** to build the report server-side; open the **Report** tab to preview, download Markdown, or open HTML.

---

## API

The backend exposes a compact HTTP API; the full schema is at `/docs`.

- `POST /api/data/import` — upload a CSV/SAV file.
- `GET /api/data/{id}`, `/variables`, `/profile`, `/table` — inspect the dataset.
- `POST /api/analysis/plan`, `/plan-structured` — get method recommendations.
- `POST /api/analysis/execute` — run a method after the safety gate; returns results, charts, and `safety_report`.
- `POST /api/safety/check` — inspect assumptions and warnings.
- `POST /api/chat/interpret` — generate a template-based interpretation.
- `POST /api/report/generate` — build a report server-side from `dataset_id`, `method_name`, and variables.
- `GET /api/dag`, `POST /api/dag/export` — inspect provenance and export Python/R/SPSS code (optionally scoped by `dataset_id`).

---

## Design

- **Statistics first** — methods are computed with Polars, SciPy, and statsmodels; results are deterministic and verifiable against SPSS/R.
- **Template before LLM** — interpretations come from explicit templates, not generated prose.
- **Provenance by default** — imports and analyses are recorded; reproducible code export is built in.
- **One contract, one registration path** — cross-layer contracts live in `quantrix.spi`; built-ins and plugins register through the same SPI entry points.

---

## License

GNU Affero General Public License v3.0 — see [LICENSE](./LICENSE).

## Citation

```bibtex
@software{quantrix2026,
  author = {Quantrix Contributors},
  title = {Quantrix: A Quantitative Research Platform for the Social Sciences},
  year = {2026},
  version = {0.2.0},
  url = {https://github.com/C1rcleW/QuantriX}
}
```

<p align="right"><a href="README.zh-CN.md">中文版 →</a></p>
