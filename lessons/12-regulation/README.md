# 第 12 讲：正则化与验证策略

## 项目简介

本项目围绕乳腺癌诊断分类，比较逻辑回归中的 L1、L2 和 Elastic Net 正则化，并考察交叉验证选参、嵌套交叉验证、测试集评价与概率校准。项目包含实验脚本、Notebook、结果表、图表、报告和课堂材料。

## 数据来源与标签

默认数据为 **Breast Cancer Wisconsin (Diagnostic, WDBC)**：569 条样本、30 个连续特征，其中恶性 212 条、良性 357 条。数据 CSV 来自本机课程仓库：

`../11-overfitting/data/wdbc.csv`

该 CSV 的 `malignant` 列以 `1` 表示恶性、`0` 表示良性；`sample_id` 和已有的 `split` 列仅用于标识/课程记录，不作为模型特征。第 12 讲脚本重新按标签分层划分数据，使用随机种子 42：训练集 341 条、验证集 114 条、锁定测试集 114 条。数据集的来源、字段和许可说明见课程仓库中的 `11-overfitting/data/README.md`。它是公开教学数据，不代表医院外部验证数据。

**注意：压缩包单独解压时不包含上述 CSV，也不包含相邻的 `github-course-harness` 目录。** 若运行时提示找不到文件，请先取得课程仓库中的 `wdbc.csv`，然后在项目目录用 `--data` 指定它的实际位置；不要将个人或受限患者数据放入公开仓库。

## 目录说明

- `scripts/run_experiments.py`：运行 E1–E3，并保存数据划分、实验结果和运行环境记录。
- `scripts/make_figures.py`、`scripts/build_report.py`：由保存的结果生成图表和课程论文。
- `scripts/build_slides.py`：生成课件。
- `notebook/`：补充 Notebook（当前目录中的 ipynb 名称带有 checkpoint 标记）。
- `outputs/results/`：已保存的 CSV 结果、划分清单和运行设置。
- `outputs/figures/`：报告图表（PNG 和 SVG）。
- `outputs/evidence.md`：结果摘要和基于数据的判断。
- `outputs/` 下的 Word 文件及项目根目录的 PDF/Word：报告成品。
- `experiment-design.md`、`protocol_before_run.md`、`student-worksheet.md`：实验方案、实验前预测和学生工作表。

## 环境要求

Python 3.10 或更新版本。实验依赖见 `requirements.txt`；生成 Word 报告和图表还需安装 `requirements-report.txt` 中的依赖。依赖安装需要网络连接，数据准备好后运行实验不需要联网。

在 Windows PowerShell 中进入本目录后执行：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install -r requirements-report.txt
```

## 运行实验

确保取得 WDBC CSV 后，先将下方路径替换成文件的实际位置。若课程仓库按默认相邻目录存放，则可以省略 `--data` 参数。

```powershell
.\.venv\Scripts\python.exe -X utf8 scripts/run_experiments.py --data "..\11-overfitting\data\wdbc.csv"
```

默认运行全部 E1、E2、E3，结果写入 `outputs/results/`。单独运行某项实验：

```powershell
.\.venv\Scripts\python.exe -X utf8 scripts/run_experiments.py --experiment E1 --data "数据文件的实际路径\wdbc.csv"
```

将 `E1` 替换为 `E2` 或 `E3` 可运行其他实验。运行结束后检查 `outputs/results/run-settings.json` 中记录的数据路径、随机种子、软件版本及数据文件 SHA-256，并查看 `outputs/results/split-summary.csv`、各实验 CSV 和 `outputs/evidence.md`。

## 重新生成报告

使用已有结果生成图表和 Word 报告：

```powershell
.\.venv\Scripts\python.exe scripts/make_figures.py
.\.venv\Scripts\python.exe scripts/build_report.py
```

也可运行 `& .\run_assignment.ps1 -UseSavedResults`。要先重跑实验再生成报告，运行 `& .\run_assignment.ps1`；需确保脚本能找到 WDBC CSV。课件由 `scripts/build_slides.py` 生成。

## 其他项目材料

- [实验前方案](protocol_before_run.md)
- [实验设计](experiment-design.md)
- [学生工作表](student-worksheet.md)
- [报告模板](report-template.md)
- [工作计划](WORKPLAN.md)
- [实测证据摘要](outputs/evidence.md)

