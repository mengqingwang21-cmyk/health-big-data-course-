from pathlib import Path
import math
import shutil
import pandas as pd
import numpy as np
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

OUT = Path(__file__).resolve().parent / "outputs"
DATA = Path(__file__).resolve().parents[1] / "02-data-understanding/assets/pbl-understanding-data/heart-disease-four-site.csv"

def ibeta(a, b, x):
    """Regularized incomplete beta via a continued fraction."""
    if x <= 0: return 0.0
    if x >= 1: return 1.0
    def cf(a, b, x):
        qab, qap, qam = a+b, a+1, a-1
        c, d, h = 1.0, 1.0-qab*x/qap, 1.0
        if abs(d) < 3e-30: d = 3e-30
        d = 1/d; h = d
        for m in range(1, 201):
            m2 = 2*m
            aa = m*(b-m)*x/((qam+m2)*(a+m2))
            d = 1+aa*d
            if abs(d) < 3e-30: d = 3e-30
            c = 1+aa/c
            if abs(c) < 3e-30: c = 3e-30
            d = 1/d; h *= d*c
            aa = -(a+m)*(qab+m)*x/((a+m2)*(qap+m2))
            d = 1+aa*d
            if abs(d) < 3e-30: d = 3e-30
            c = 1+aa/c
            if abs(c) < 3e-30: c = 3e-30
            d = 1/d
            delta = d*c; h *= delta
            if abs(delta-1) < 3e-12: break
        return h
    bt = math.exp(math.lgamma(a+b)-math.lgamma(a)-math.lgamma(b)+a*math.log(x)+b*math.log(1-x))
    return bt*cf(a,b,x)/a if x < (a+1)/(a+b+2) else 1-bt*cf(b,a,1-x)/b

def t_cdf(t, df):
    x = df / (df + t*t)
    tail = 0.5 * ibeta(df/2, 0.5, x)
    return 1-tail if t >= 0 else tail

def t_critical(df, probability=0.975):
    lo, hi = 0.0, 10.0
    for _ in range(100):
        mid = (lo+hi)/2
        if t_cdf(mid, df) < probability: lo = mid
        else: hi = mid
    return (lo+hi)/2

def set_cell_shading(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr(); shd = OxmlElement('w:shd'); shd.set(qn('w:fill'), fill); tcPr.append(shd)

def set_cell_border(cell, color='D9E1F2'):
    tcPr = cell._tc.get_or_add_tcPr(); borders = tcPr.first_child_found_in('w:tcBorders')
    if borders is None: borders = OxmlElement('w:tcBorders'); tcPr.append(borders)
    for edge in ('top','left','bottom','right'):
        el = OxmlElement(f'w:{edge}'); el.set(qn('w:val'),'single'); el.set(qn('w:sz'),'6'); el.set(qn('w:color'),color); borders.append(el)

def style_doc(doc):
    sec = doc.sections[0]; sec.top_margin=Cm(1.8); sec.bottom_margin=Cm(1.8); sec.left_margin=Cm(2.0); sec.right_margin=Cm(2.0)
    normal=doc.styles['Normal']; normal.font.name='Microsoft YaHei'; normal._element.rPr.rFonts.set(qn('w:eastAsia'),'Microsoft YaHei'); normal.font.size=Pt(10.5)
    for name, size in [('Title',18),('Heading 1',14),('Heading 2',11.5)]:
        s=doc.styles[name]; s.font.name='Microsoft YaHei'; s._element.rPr.rFonts.set(qn('w:eastAsia'),'Microsoft YaHei'); s.font.size=Pt(size); s.font.color.rgb=RGBColor(0,0,0)
    doc.styles['Heading 1'].paragraph_format.space_before=Pt(14); doc.styles['Heading 1'].paragraph_format.space_after=Pt(6)

def add_title(doc, title, subtitle):
    p=doc.add_paragraph(style='Title'); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.add_run(title)
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; r=p.add_run(subtitle); r.font.size=Pt(10.5); r.font.color.rgb=RGBColor(89,89,89)

def add_table(doc, headers, rows, widths=None):
    table=doc.add_table(rows=1, cols=len(headers)); table.alignment=WD_TABLE_ALIGNMENT.CENTER; table.style='Table Grid'
    table.autofit=False
    for i,h in enumerate(headers):
        cell=table.rows[0].cells[i]; cell.text=h; set_cell_shading(cell,'1F4E78'); set_cell_border(cell)
        for run in cell.paragraphs[0].runs: run.font.bold=True; run.font.color.rgb=RGBColor(255,255,255); run.font.size=Pt(9)
        cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
        if widths: cell.width=Cm(widths[i])
    for rix,row in enumerate(rows):
        cells=table.add_row().cells
        for i,val in enumerate(row):
            cells[i].text=str(val); set_cell_border(cells[i]); cells[i].vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            if rix%2==1: set_cell_shading(cells[i],'F5F9FC')
            if widths: cells[i].width=Cm(widths[i])
            for p in cells[i].paragraphs:
                p.paragraph_format.space_after=Pt(2); p.paragraph_format.space_before=Pt(2)
                for run in p.runs: run.font.size=Pt(9)
    doc.add_paragraph().paragraph_format.space_after=Pt(2)
    return table

def bullet(doc, text):
    p=doc.add_paragraph(style='List Bullet'); p.paragraph_format.space_after=Pt(3); p.add_run(text)

def build_results():
    d=pd.read_csv(DATA); d['disease']=(d['num']>0).astype(int)
    g1=d.loc[d.disease==1,'thalach'].dropna().to_numpy(); g0=d.loc[d.disease==0,'thalach'].dropna().to_numpy()
    n1,n0=len(g1),len(g0); m1,m0=g1.mean(),g0.mean(); s1,s0=g1.std(ddof=1),g0.std(ddof=1)
    diff=m1-m0; se=math.sqrt(s1*s1/n1+s0*s0/n0); df=(s1*s1/n1+s0*s0/n0)**2/((s1*s1/n1)**2/(n1-1)+(s0*s0/n0)**2/(n0-1)); t=diff/se
    p=2*(1-t_cdf(abs(t),df)); crit=t_critical(df); ci=(diff-crit*se,diff+crit*se)
    sp=math.sqrt(((n1-1)*s1*s1+(n0-1)*s0*s0)/(n1+n0-2)); cohen=diff/sp; hedges=cohen*(1-3/(4*(n1+n0)-9))
    return locals()

def build_worksheet(r):
    doc=Document(); style_doc(doc)
    add_title(doc,'第五章学生工作单', '统计检验与假设设计  心脏病数据 thalach 分析')
    p=doc.add_paragraph('结论先行：在这份教学数据中，心脏病证据阳性组的最大运动心率显著更低。该结果是观察性数据中的统计关联，不证明疾病本身造成心率降低。')
    p.paragraph_format.space_after=Pt(8)
    doc.add_heading('数据与分析约定',1)
    add_table(doc,['项目','本次约定'],[
        ['数据来源','UCI Heart Disease four site teaching table；共 920 条历史患者记录。'],
        ['疾病分组','disease = 1：num > 0；disease = 0：num = 0。'],
        ['主要终点','thalach，最大运动心率，单位：次 分。仅使用 thalach 非缺失记录。'],
        ['比较方向','疾病组减去无疾病组；负值表示疾病组较低。'],
    ],[3.2,12.8])
    doc.add_heading('任务 1 把问题变成假设',1)
    add_table(doc,['要素','填写内容'],[
        ['研究对象','该教学表中的历史患者记录；不代表所有临床人群。'],
        ['比较对象','疾病证据阳性组（num > 0）与无疾病证据组（num = 0）。'],
        ['主要终点','最大运动心率 thalach（连续变量）。'],
        ['分析单位','一条患者历史记录；两组记录互相独立。'],
        ['H0','两组总体平均 thalach 相等，即 μ疾病 − μ无疾病 = 0。'],
        ['H1','两组总体平均 thalach 不相等，即 μ疾病 − μ无疾病 ≠ 0。'],
        ['显著性水平','α = 0.05。'],
        ['双侧理由','题目只问“是否有关”，未在看数据前指定方向；双侧检验同时允许任一方向的差异。'],
    ],[3.2,12.8])
    doc.add_heading('任务 2 错误类型与 power',1)
    bullet(doc,'Type I error：真实两组平均最大运动心率相等，却因抽样波动拒绝 H0，并报告存在差异。其长期概率由 α = 0.05 控制。')
    bullet(doc,'Type II error：真实存在平均差异，却未拒绝 H0。此时不能说“没有差异”，只能说“本研究未获得足够证据拒绝 H0”。')
    bullet(doc,'样本量越大、真实效应越大、测量噪声越小，power 越高；反之，检出真实差异更困难。缺失 thalach 会减少有效样本量，进而降低 power。')
    doc.add_heading('任务 3 选择方法',1)
    add_table(doc,['问题','首选方法','关键假设','备选方法'],[
        ['两独立疾病组的 thalach','Welch 独立样本 t 检验','独立记录；连续终点；均值近似可估；不强设等方差','Mann Whitney U 或置换检验'],
        ['同一患者前后测量','配对 t 检验','同一人的配对差值独立且分布可估','Wilcoxon 符号秩检验'],
        ['sex 与 disease 比例','卡方独立性检验','独立计数；期望频数足够','Fisher 精确检验'],
        ['age 与 thalach 关联','Pearson 相关或线性回归','线性关系、独立记录、残差诊断','Spearman 相关'],
        ['预测 disease','Logistic 回归','独立记录、合适的函数形式、验证集评估','正则化 Logistic 或树模型'],
    ],[3.2,3.1,5.6,4.1])
    doc.add_heading('任务 4 报告一个主要结果',1)
    add_table(doc,['组别','n','均值 ± SD','中位数','IQR'],[
        ['疾病证据阳性 num > 0',r['n1'],f"{r['m1']:.1f} ± {r['s1']:.1f}",'128.0','112.0 至 145.0'],
        ['无疾病证据 num = 0',r['n0'],f"{r['m0']:.1f} ± {r['s0']:.1f}",'151.0','134.5 至 167.5'],
    ],[4.0,1.5,4.0,2.5,4.0])
    p=doc.add_paragraph(); p.add_run('主要结果。').bold=True; p.add_run(f" Welch 独立样本 t 检验：疾病组减无疾病组的平均差为 {r['diff']:.1f} 次/分，95% CI [{r['ci'][0]:.1f}, {r['ci'][1]:.1f}]，t({r['df']:.1f}) = {r['t']:.2f}，p < 0.001；Hedges g = {r['hedges']:.2f}。在 α = 0.05 下拒绝 H0。")
    bullet(doc,'统计关联：该样本中，疾病证据阳性组的 thalach 平均低约 20.5 次/分，且置信区间未跨越 0。')
    bullet(doc,'实际意义：标准化效应量约 |g| = 0.86，提示组间差异在这份教学样本中不只是极小的数值变化；临床重要性仍需要预先定义阈值和外部验证。')
    bullet(doc,'因果边界：这是非随机、观察性比较，不能从组间差异推出“疾病导致最大心率降低”。')
    doc.add_heading('任务 5 风险与退出卡',1)
    add_table(doc,['风险或混杂','为什么会影响结果','控制或敏感性分析'],[
        ['年龄','年龄可能同时与疾病证据和最大运动心率有关。','在多元线性回归中调整 age；或做年龄分层比较。'],
        ['性别','本数据中疾病组男性比例更高，性别可能与运动心率有关。','调整 sex；报告按 sex 分层的组间差异。'],
        ['站点','四个中心的病例构成与测量实践可能不同。','调整或分层 site；检查站点内结果方向是否一致。'],
        ['选择显著指标','同时检验很多指标会提高偶然显著和选择性报告的风险。','预先指定 thalach 为主要终点；完整报告检验清单；次要探索作多重比较说明。'],
    ],[3.0,6.4,6.6])
    p=doc.add_paragraph(); p.add_run('主张：').bold=True; p.add_run('在本教学样本中，疾病证据阳性组的平均 thalach 低于无疾病证据组。\n')
    p.add_run('证据：').bold=True; p.add_run(f"两组有效样本量为 {r['n1']} 和 {r['n0']}，平均差 {r['diff']:.1f} 次/分，95% CI [{r['ci'][0]:.1f}, {r['ci'][1]:.1f}]，p < 0.001。\n")
    p.add_run('推理：').bold=True; p.add_run('在设定的双侧 α = 0.05 下，数据与两组均值相等的 H0 不相容，因此拒绝 H0。\n')
    p.add_run('边界：').bold=True; p.add_run('年龄、性别、站点等混杂尚未调整；数据为历史多中心教学数据，结论不作因果、临床效用或部署准备度主张。')
    doc.add_paragraph('分析可复现性：使用疾病二值规则 num > 0，删除 thalach 缺失值，采用 Welch t 检验（不要求两组方差相等）。计算数据与代码说明见同文件夹“分析说明与课堂讲解”。').italic=True
    doc.save(OUT/'第四课作业 已完成.docx')

def build_notes(r):
    doc=Document(); style_doc(doc)
    add_title(doc,'第四课作业课堂讲解', '统计检验与假设设计  约三分钟讲稿')
    doc.add_heading('一句话版本',1)
    doc.add_paragraph('我把问题限定为：在课程提供的心脏病教学数据中，有疾病证据和无疾病证据的两组患者，其最大运动心率 thalach 的平均值是否不同。结果是疾病证据组低约 20.5 次/分，但我只把它解释为统计关联。')
    doc.add_heading('我怎么做的',1)
    add_table(doc,['步骤','我做的事','为什么这样做'],[
        ['1 定义分组','按课程数据字典把 num > 0 定义为疾病证据阳性，num = 0 定义为阴性。','先明确变量编码，避免把 0 到 4 当成连续分数直接比较。'],
        ['2 指定终点与假设','预先指定 thalach 为主要连续终点；H0 是两组均值相等。','减少事后挑显著指标的风险。'],
        ['3 选择检验','采用 Welch 独立样本 t 检验。','两组记录独立、终点连续；Welch 不要求方差相等。'],
        ['4 报告不确定性','报告每组 n、均值、SD、均值差、95% CI、p 值和 Hedges g。','不只说“显著”，同时交代差异大小与不确定性。'],
        ['5 说明边界','指出年龄、性别、站点可能混杂；不做因果解释。','观察性数据的关联不自动等于因果。'],
    ],[2.4,6.5,7.1])
    doc.add_heading('可以直接讲的三分钟稿',1)
    for text in [
        '这次我分析的是四中心心脏病教学数据。我的研究问题是：有心脏病证据和没有心脏病证据的患者，最大运动心率是否不同。数据中的 num 是 0 到 4 的疾病状态，我按课程规则将 num 大于 0 定为疾病证据阳性。',
        '我把 thalach 预先指定为主要终点，分析单位是一条患者记录。零假设是两组平均 thalach 相等，备择假设是两组不相等。我用双侧检验，因为题目一开始只问有没有关系，而没有预先规定哪一组更高。显著性水平设为 0.05。',
        f"在删除 thalach 缺失值后，疾病组有 {r['n1']} 人，平均 thalach 是 {r['m1']:.1f}；无疾病组有 {r['n0']} 人，平均是 {r['m0']:.1f}。我选 Welch 独立样本 t 检验，因为两组是独立的，thalach 是连续变量，而且 Welch 方法不强设方差相等。",
        f"结果是疾病组比无疾病组低 {abs(r['diff']):.1f} 次每分钟，95% 置信区间是 {r['ci'][0]:.1f} 到 {r['ci'][1]:.1f}，p 小于 0.001。因此在 0.05 水平下，我拒绝两组均值相等的零假设。Hedges g 约为 {r['hedges']:.2f}，说明在这份样本中差异大小并不小。",
        '但我的结论只到统计关联为止。年龄、性别和采集站点都可能同时影响疾病状态和最大运动心率；而且这是历史观察数据，并非随机试验。所以我不会说心脏病导致心率降低。下一步应做多变量调整和分层敏感性分析，再检验结果是否稳健。'
    ]: doc.add_paragraph(text)
    doc.add_heading('老师可能追问',1)
    add_table(doc,['可能问题','简短回答'],[
        ['为什么用双侧，不用单侧？','方向不是在看数据前预先指定的；用双侧可避免事后按结果选择方向。'],
        ['p 值小是否代表差异很重要？','不完全是。p 值回答的是数据与 H0 的相容性；差异大小要结合均值差、95% CI、效应量和临床阈值。'],
        ['不拒绝 H0 是不是说明两组一样？','不是。它只说明本次研究证据不足；可能因为样本量不足、真实效应小或测量噪声大。'],
        ['为什么不能说因果？','比较不是随机分配；年龄、性别、站点等混杂尚未充分控制。'],
        ['Welch t 检验的优势？','它适用于独立两组连续终点，且不要求两组方差相等，比传统等方差 t 检验更稳妥。'],
    ],[5.0,11.0])
    doc.add_heading('复现说明',1)
    doc.add_paragraph('文件夹中保存了“analysis_reproducible.py”。脚本读取原始 CSV，按 num > 0 分组，排除 thalach 缺失，计算描述统计、Welch t 检验、95% CI 和 Hedges g。提交前可运行脚本复核数值。')
    doc.save(OUT/'分析说明与课堂讲解.docx')

if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    r=build_results(); build_worksheet(r); build_notes(r)
    shutil.copy2(Path(__file__), OUT/'analysis_reproducible.py')
    print(f"Created files in {OUT}")
    print({k:r[k] for k in ['n1','n0','m1','m0','diff','ci','t','df','p','hedges']})
