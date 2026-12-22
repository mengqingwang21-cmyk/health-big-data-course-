# LocBench · 蛋白质亚细胞定位多标签分类

[论文 Word](submission/亚细胞定位多标签分类研究_9.0.docx) · [论文 PDF](submission/亚细胞定位多标签分类研究_9.0.pdf) · [课堂汇报 PPT](submission/亚细胞定位_流程讲解版4.0.pptx) · [AI 使用与核验说明](docs/AI_USAGE.md)

给定一条氨基酸序列，能否在减少误报的同时找回多个已知位置？本项目复现课程论文的五组基线，并补充 HPA 对照、分类链数量消融与阈值敏感性分析。

[实验设计与结果](docs/experiments.md) · [参考输出](reference/) · [数据与权重校验值](configs/inputs.json)

![补充实验](reference/supplement.png)

## 快速开始

所有命令在包含 `run.py` 的项目目录下执行。使用 Python 3.9，建议创建独立环境。以下命令使用当前激活环境中的 Python。Windows 可用 conda，Linux 可用 venv。Windows 本次使用 Python 3.9.19、RTX 4060 Laptop 8 GB 和 16 GB 系统内存。只有提取向量需要 CUDA。

```bash
conda create -n locbench python=3.9.19 -y
conda activate locbench
python -m pip install -r requirements.txt
python run.py test
```

### 选择复现方式

|持有的文件|命令|运行内容|
|---|---|---|
|仅源码或精简包|见下方 full|从原始 CSV 和预训练模型开始|
|本地完整目录，已有 data 和 embeddings| `python run.py cached --workers 2` |重训所有分类器、生成统计和图|
|完整目录，另有 results 和 cache/chains| `python run.py replay` |重算补充统计、绘图和核查，不训练|
|完整目录，核查已有输出| `python run.py check` |逐项重算指标并对照参考值|

### 从零复现

在有 NVIDIA CUDA 的环境安装 PyTorch 2.2.2 对应的 GPU 版本。下例使用 CUDA 12.1 轮子。中文图需要 Microsoft YaHei、Noto Sans CJK SC、PingFang SC 等字体之一。Ubuntu 可安装 fonts-noto-cjk。无字体时可分阶段运行，跳过 plot。

```bash
python -m pip install torch==2.2.2 --index-url https://download.pytorch.org/whl/cu121
python -m pip install -r requirements-full.txt
python -c "import torch; print(torch.cuda.is_available())"
python run.py full --workers 2
```

完整顺序为 `fetch → embed → baseline → extra → evaluate → plot → check`。各阶段均可用 `python run.py 阶段名` 单独运行。首次下载需联网。若上游链接变化，按 configs/inputs.json 的文件名和摘要放置原始版本。运行前检查磁盘和可用内存，内存紧张时使用 `--workers 1`。

论文 8.0 的图 5 由 src/threshold_plot.py 从 results/thresholds.csv 绘制。python run.py plot 会同时生成该图。表 5 至表 7 的来源依次为 external.csv、external_labels.csv 和 chains.csv。

## 本次新增实验

在五组基线完成后执行下面三步。extra 使用现有向量重新拟合全量 BR 和 50 条单折分类链。evaluate 同时读取基线阶段保存的 CC 独立测试结果和 BR、CC 折外得分。

```bash
python run.py extra --workers 4
python run.py evaluate
python run.py check
```

若训练中断且输入和参数均未变，可用 `python run.py extra --workers 2 --resume` 跳过已完成的链。BR 会重训。embed 会复用已存在的分片。**若更换数据、编码器、标签或划分，请使用新的工作目录**，避免复用旧分片。重新运行会覆盖 results、models 和 paper 同名输出，reference 保留本次参考值。

## 目录与入口

|路径|内容|
|---|---|
|src/fetch.py、src/embed.py|下载与 SHA-256 核对、AAC、ESM-2 分段池化|
|src/classify.py|五组基线、校准、折外预测和 CC 的 HPA 验证|
|src/train_extra.py、src/evaluate.py|补充拟合、按折与合并统计|
|src/fig7.py、src/error_figure.py、src/supplement.py|原论文图 2–4 与补充图，图 1 为示意图|
|configs/|数据版本和配色|
|tests/|合成数据单测与真实输出检查|
|reference/|本次汇总 CSV、补充图和输入版本信息|
|data/、embeddings/、models/|本地数据、分片向量与模型|
|results/、paper/、logs/、cache/|预测及指标、图、日志和中间结果|

## 数据来源与共享

原始数据来自 [DeepLoc 2.0](https://services.healthtech.dtu.dk/services/DeepLoc-2.0/)，预训练权重来自 [ESM](https://github.com/facebookresearch/esm)。使用前请查看原项目的数据及模型使用条款。精简源码包仅含代码、说明与汇总结果，不含原始序列、逐样本预测、模型、个人路径或缓存。项目尚未指定对外软件许可证。不要加载来源不明的 pickle 或 joblib。

论文对应结果使用原版冻结模型和既定划分，跨设备、数值库及字体可能导致小幅差异。check 验证内部一致性并报告相对参考值的最大偏差，偏差不会被自动解释为统计显著性。

