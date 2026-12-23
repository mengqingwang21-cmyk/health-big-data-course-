"""Assemble the editable Chinese course paper from E1–E3 outputs."""
import copy
import re
from statistics import mean, stdev

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from make_figures import FIGURES, LESSON, RESULTS, read_csv

OUT = LESSON / "outputs/正则化与验证策略_课程论文.docx"
TITLE = "正则化与验证策略对乳腺肿块分类模型评价的影响"
INK = RGBColor.from_string("000000")
MODEL_NAMES = {"Nearly unregularized": "近似无惩罚", "L1": "L1", "L2": "L2", "Elastic Net": "Elastic Net"}
INLINE_TOKEN = re.compile(r"log10\(C\)|10\^6|10⁻⁶|10⁶|Pipeline|StratifiedKFold|\bC\b|λ|β")


def number(value, digits=4):
    return f"{float(value):.{digits}f}"


def percent(value):
    return f"{float(value):.1%}"


def mr(text, style="i"):
    run = OxmlElement("m:r")
    rpr = OxmlElement("m:rPr")
    if style:
        sty = OxmlElement("m:sty")
        sty.set(qn("m:val"), style)
        rpr.append(sty)
    run.append(rpr)
    value = OxmlElement("m:t")
    value.set(qn("xml:space"), "preserve")
    value.text = str(text)
    run.append(value)
    return run


def msub(base, sub):
    node = OxmlElement("m:sSub")
    node.append(OxmlElement("m:sSubPr"))
    elem, sub_elem = OxmlElement("m:e"), OxmlElement("m:sub")
    elem.append(base); sub_elem.append(sub)
    node.extend((elem, sub_elem))
    return node


def msup(base, sup):
    node = OxmlElement("m:sSup")
    node.append(OxmlElement("m:sSupPr"))
    elem, sup_elem = OxmlElement("m:e"), OxmlElement("m:sup")
    elem.append(base); sup_elem.append(sup)
    node.extend((elem, sup_elem))
    return node


def mfrac(numerator, denominator):
    node = OxmlElement("m:f")
    node.append(OxmlElement("m:fPr"))
    num, den = OxmlElement("m:num"), OxmlElement("m:den")
    _append_math(num, numerator); _append_math(den, denominator)
    node.extend((num, den))
    return node


def math_block(doc, *nodes):
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(2)
    paragraph.paragraph_format.space_after = Pt(5)
    wrapper = OxmlElement("m:oMathPara")
    props = OxmlElement("m:oMathParaPr")
    justify = OxmlElement("m:jc")
    justify.set(qn("m:val"), "center")
    props.append(justify)
    wrapper.append(props)
    omath = OxmlElement("m:oMath")
    for node in nodes:
        _append_math(omath, node)
    wrapper.append(omath)
    paragraph._p.append(wrapper)
    return paragraph


def math_inline(paragraph, node):
    wrapper = OxmlElement("m:oMath")
    _append_math(wrapper, node)
    paragraph._p.append(wrapper)


def equation(doc, name):
    beta = mr("β")
    loss = mr("L")
    if name == "standardize":
        left = msub(mr("z"), mr("ij"))
        numerator = [msub(mr("x"), mr("ij")), mr(" − "), msub(mr("μ"), mr("j,train"))]
        denominator = msub(mr("s"), mr("j,train"))
        math_block(doc, left, mr(" = "), mfrac(_math_seq(*numerator), denominator))
    elif name == "loss":
        summation = _nary("∑", mr("i=1"), mr("n"), _math_seq(
            msub(mr("y"), mr("i")), mr(" log "), msub(mr("p"), mr("i")),
            mr(" + (1−"), msub(mr("y"), mr("i")), mr(") log(1−"),
            msub(mr("p"), mr("i")), mr(")")))
        math_block(doc, loss, mr("(β) = −"), mfrac(mr("1"), mr("n")), summation)
    elif name in ("objective_l1", "objective_l2", "objective_en"):
        tag = {"objective_l1": "L1", "objective_l2": "L2", "objective_en": "EN"}[name]
        left = msub(msup(mr("β"), mr("ˆ")), mr(tag, "p"))
        norm_base = _delim("‖", beta)
        if name == "objective_l1":
            penalty = _math_seq(mr("λ"), msub(norm_base, mr("1")))
        elif name == "objective_l2":
            penalty = _math_seq(mfrac(mr("λ"), mr("2")), msup(norm_base, mr("2")))
        else:
            l1 = _math_seq(mr("α"), msub(norm_base, mr("1")))
            l2 = _math_seq(mfrac(mr("1−α"), mr("2")), msup(norm_base, mr("2")))
            penalty = _math_seq(mr("λ["), l1, mr(" + "), l2, mr("]"))
        argmin = msub(mr("arg min", "p"), mr("β"))
        math_block(doc, left, mr(" = "), argmin, mr(" {"), loss, mr("(β) + "), penalty, mr("}"))
    elif name == "probability":
        ui = msub(mr("u"), mr("i"))
        pi = msub(mr("p"), mr("i"))
        exponent = msup(mr("e"), _math_seq(mr("−"), ui))
        beta0 = msub(mr("β"), mr("0"))
        zi = msub(mr("z"), mr("i"))
        math_block(doc, pi, mr(" = "), mfrac(mr("1"), _math_seq(mr("1 + "), exponent)),
                   mr(";  "), ui, mr(" = "), beta0, mr(" + "), msup(zi, mr("T")), beta,
                   mr(";  λ ∝ "), msup(mr("C"), mr("−1")))
    elif name == "nested_select":
        theta = msub(msup(mr("θ"), mr("ˆ")), mr("k"))
        inner = msub(mr("AUC"), mr("inner,k"))
        math_block(doc, theta, mr(" = "), msub(mr("arg max", "p"), mr("θ")), inner, mr("(θ)"))
    elif name == "nested_mean":
        outer = msub(mr("AUC"), mr("outer"))
        auc_k = msub(mr("AUC"), mr("k"))
        sum_node = _nary("∑", mr("k=1"), mr("K"), auc_k)
        math_block(doc, outer, mr(" = "), mfrac(mr("1"), mr("K")), sum_node)
    elif name == "brier":
        pi, yi = msub(mr("p"), mr("i")), msub(mr("y"), mr("i"))
        term = msup(_delim("(", _math_seq(pi, mr("−"), yi)), mr("2"))
        math_block(doc, mr("Brier = "), mfrac(mr("1"), mr("n")),
                   _nary("∑", mr("i=1"), mr("n"), term))
    elif name == "interval":
        lo = msub(mr("Q"), mr("0.025")); hi = msub(mr("Q"), mr("0.975"))
        math_block(doc, mr("95% CI = ["), lo, _delim("(", mr("T*")),
                   mr(", "), hi, _delim("(", mr("T*")), mr("]"))
    elif name == "c_near_unregularized":
        math_block(doc, mr("C = "), msup(mr("10"), mr("6")))
    elif name == "logc":
        math_inline_node = msub(mr("log", "p"), mr("10"))
        paragraph = doc.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        math_inline(paragraph, _math_seq(math_inline_node, _delim("(", mr("C"))))


def _replace_run_text(run, value):
    texts = run._r.findall(qn("w:t"))
    if texts:
        texts[0].text = value
        texts[0].set(qn("xml:space"), "preserve")
        for extra in texts[1:]:
            run._r.remove(extra)
    else:
        node = OxmlElement("w:t")
        node.set(qn("xml:space"), "preserve")
        node.text = value
        run._r.append(node)


def inline_token_node(token):
    if token == "log10(C)":
        return _math_seq(msub(mr("log", "p"), mr("10")), _delim("(", mr("C")))
    if token in {"10⁶", "10^6"}:
        return msup(mr("10"), mr("6"))
    if token == "10⁻⁶":
        return msup(mr("10"), mr("−6"))
    return mr(token)


def apply_inline_math_and_code(doc):
    paragraphs = list(doc.paragraphs)
    for table_obj in doc.tables:
        for row in table_obj.rows:
            for cell in row.cells:
                paragraphs.extend(cell.paragraphs)
    for paragraph in paragraphs:
        for run in list(paragraph.runs):
            if not INLINE_TOKEN.search(run.text or ""):
                continue
            parts, pos = [], 0
            for match in INLINE_TOKEN.finditer(run.text):
                if match.start() > pos:
                    parts.append(("text", run.text[pos:match.start()]))
                token = match.group()
                parts.append(("code" if token in {"Pipeline", "StratifiedKFold"} else "math", token))
                pos = match.end()
            if pos < len(run.text):
                parts.append(("text", run.text[pos:]))
            parent = run._r.getparent()
            insert_at = parent.index(run._r)
            parent.remove(run._r)
            for kind, value in parts:
                if kind == "math":
                    omath = OxmlElement("m:oMath")
                    _append_math(omath, inline_token_node(value))
                    parent.insert(insert_at, omath)
                else:
                    new_run = copy.deepcopy(run._r)
                    _replace_run_text(type("RunProxy", (), {"_r": new_run})(), value)
                    if kind == "code":
                        rpr = new_run.get_or_add_rPr()
                        rfonts = rpr.rFonts
                        if rfonts is None:
                            rfonts = OxmlElement("w:rFonts")
                            rpr.insert(0, rfonts)
                        for font in ("ascii", "hAnsi", "eastAsia", "cs"):
                            rfonts.set(qn(f"w:{font}"), "Consolas")
                        sz = rpr.find(qn("w:sz"))
                        if sz is None:
                            sz = OxmlElement("w:sz"); rpr.append(sz)
                        sz.set(qn("w:val"), "18")
                    parent.insert(insert_at, new_run)
                insert_at += 1


def _math_seq(*nodes):
    seq = OxmlElement("m:e")
    for node in nodes:
        if isinstance(node, (list, tuple)):
            for child in node:
                seq.append(child)
        else:
            seq.append(node)
    return seq


def _append_math(parent, node):
    if node.tag == qn("m:e"):
        for child in list(node):
            parent.append(child)
    else:
        parent.append(node)


def _delim(begin, *nodes):
    delim = OxmlElement("m:d")
    props = OxmlElement("m:dPr")
    b = OxmlElement("m:begChr"); b.set(qn("m:val"), begin)
    e = OxmlElement("m:endChr"); e.set(qn("m:val"), "‖" if begin == "‖" else ("|" if begin == "|" else ")"))
    props.extend((b, e)); delim.append(props)
    inner = OxmlElement("m:e")
    for node in nodes:
        _append_math(inner, node)
    delim.append(inner)
    return delim


def _nary(symbol, lower, upper, body):
    node = OxmlElement("m:nary")
    props = OxmlElement("m:naryPr")
    char = OxmlElement("m:chr"); char.set(qn("m:val"), symbol)
    loc = OxmlElement("m:limLoc"); loc.set(qn("m:val"), "undOvr")
    props.extend((char, loc)); node.append(props)
    sub, sup, expr = OxmlElement("m:sub"), OxmlElement("m:sup"), OxmlElement("m:e")
    sub.append(lower); sup.append(upper); _append_math(expr, body)
    node.extend((sub, sup, expr))
    return node


def configure(doc):
    section = doc.sections[0]
    section.page_height, section.page_width = Cm(29.7), Cm(21)
    section.left_margin = section.right_margin = Cm(2.0)
    section.top_margin, section.bottom_margin = Cm(2.15), Cm(2.0)
    section.header_distance = section.footer_distance = Cm(0.85)
    section.different_first_page_header_footer = False
    for style_name, size, cjk in (
        ("Normal", 10.5, "宋体"), ("Title", 18, "黑体"),
        ("Heading 1", 13, "黑体"), ("Heading 2", 11, "黑体"),
        ("Caption", 9, "宋体"),
    ):
        style = doc.styles[style_name]
        style.font.name = "Calibri"
        style.font.size = Pt(size)
        style.font.color.rgb = INK
        style.element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), cjk)
    normal = doc.styles["Normal"].paragraph_format
    normal.space_after, normal.line_spacing = Pt(4), 1.18
    for name in ("Heading 1", "Heading 2"):
        style = doc.styles[name].paragraph_format
        style.space_before, style.space_after = Pt(8), Pt(4)
    caption = doc.styles["Caption"]
    caption.font.italic = False
    caption.font.color.rgb = RGBColor(0, 0, 0)
    caption.paragraph_format.space_before, caption.paragraph_format.space_after = Pt(3), Pt(5)
    header = section.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.LEFT
    header.paragraph_format.tab_stops.add_tab_stop(Cm(8.5), WD_TAB_ALIGNMENT.CENTER)
    header.paragraph_format.tab_stops.add_tab_stop(Cm(16.8), WD_TAB_ALIGNMENT.RIGHT)
    for text in ("健康大数据实践　第 12 讲", "\t正则化与验证策略", "\t"):
        run = header.add_run(text)
        run.font.name = "Times New Roman"
        run.font.size = Pt(8.5)
        run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "宋体")
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    header._p.append(field)
    p_pr = header._p.get_or_add_pPr()
    p_bdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "3")
    bottom.set(qn("w:color"), "000000")
    p_bdr.append(bottom)
    p_pr.append(p_bdr)
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.core_properties.title = TITLE
    doc.core_properties.subject = "WDBC 正则化、嵌套交叉验证与校准"
    doc.core_properties.author = ""


def table(doc, title, headers, rows, note=None):
    cap = doc.add_paragraph(title, style="Caption")
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.keep_with_next = True
    cap.paragraph_format.space_before = Pt(5)
    cap.paragraph_format.space_after = Pt(3)
    grid = doc.add_table(rows=1, cols=len(headers))
    # Journal-style three-line table: no vertical rules or cell shading.
    tbl_pr = grid._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "bottom"):
        border = OxmlElement(f"w:{edge}")
        border.set(qn("w:val"), "single")
        border.set(qn("w:sz"), "10" if edge == "top" else "8")
        border.set(qn("w:space"), "0")
        border.set(qn("w:color"), "000000")
        borders.append(border)
    for edge in ("left", "right", "insideH", "insideV"):
        border = OxmlElement(f"w:{edge}")
        border.set(qn("w:val"), "nil")
        borders.append(border)
    tbl_pr.append(borders)
    grid.autofit = True
    header = grid.rows[0]
    header._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
    for index, values in enumerate((headers, *rows)):
        row = header if index == 0 else grid.add_row()
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for col, value in enumerate(values):
            cell = row.cells[col]
            par = cell.paragraphs[0]
            par.alignment = (WD_ALIGN_PARAGRAPH.CENTER if index == 0 or len(headers) > 2 or col == 0
                             else WD_ALIGN_PARAGRAPH.LEFT)
            par.paragraph_format.space_before = Pt(2)
            par.paragraph_format.space_after = Pt(2)
            par.paragraph_format.line_spacing = 1.05
            run = par.add_run(str(value))
            run.font.name = "Times New Roman"
            run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "宋体")
            run.font.size = Pt(8.2)
            run.font.color.rgb = RGBColor(0, 0, 0)
            tc_borders = OxmlElement("w:tcBorders")
            for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
                border = OxmlElement(f"w:{edge}")
                border.set(qn("w:val"), "nil")
                tc_borders.append(border)
            cell._tc.get_or_add_tcPr().append(tc_borders)
            if index in (0, 1, len(rows)):
                if index == 0:
                    top = OxmlElement("w:top")
                    top.set(qn("w:val"), "single")
                    top.set(qn("w:sz"), "12")
                    top.set(qn("w:space"), "0")
                    top.set(qn("w:color"), "000000")
                    tc_borders.append(top)
                if index == len(rows):
                    bottom = OxmlElement("w:bottom")
                    bottom.set(qn("w:val"), "single")
                    bottom.set(qn("w:sz"), "12")
                    bottom.set(qn("w:space"), "0")
                    bottom.set(qn("w:color"), "000000")
                    tc_borders.append(bottom)
            if index == 0:
                run.bold = True
                bottom = OxmlElement("w:bottom")
                bottom.set(qn("w:val"), "single")
                bottom.set(qn("w:sz"), "6")
                bottom.set(qn("w:space"), "0")
                bottom.set(qn("w:color"), "000000")
                for existing in tc_borders.findall(qn("w:bottom")):
                    tc_borders.remove(existing)
                tc_borders.append(bottom)
    if note:
        note_par = doc.add_paragraph(note, style="Caption")
        note_par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        note_par.paragraph_format.space_before = Pt(0)
        note_par.paragraph_format.space_after = Pt(5)


def picture(doc, stem, caption, width=7.8):
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.space_after = Pt(0)
    par.paragraph_format.keep_with_next = True
    image_path = FIGURES / f"{stem}.png"
    if not image_path.exists():
        raise FileNotFoundError(f"Required paper figure is missing: {image_path}")
    par.add_run().add_picture(str(image_path), width=Cm(min(width, 7.8)))
    cap = doc.add_paragraph(caption, style="Caption")
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER


def set_columns(section, count, spacing=425):
    cols = section._sectPr.find(qn("w:cols"))
    if cols is None:
        cols = OxmlElement("w:cols")
        section._sectPr.append(cols)
    cols.set(qn("w:num"), str(count))
    cols.set(qn("w:space"), str(spacing))
    cols.set(qn("w:sep"), "0")


def picture_wide_top(doc, stem, caption):
    wide = doc.add_section(WD_SECTION.CONTINUOUS)
    wide.left_margin = wide.right_margin = Cm(2.0)
    wide.top_margin, wide.bottom_margin = Cm(2.15), Cm(2.0)
    wide.header_distance = wide.footer_distance = Cm(0.85)
    set_columns(wide, 1)
    image_par = doc.add_paragraph()
    image_par.paragraph_format.page_break_before = True
    image_par.paragraph_format.space_after = Pt(0)
    image_par.paragraph_format.keep_with_next = True
    image_par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    image_par.add_run().add_picture(str(FIGURES / f"{stem}.png"), width=Cm(16.8))
    cap = doc.add_paragraph(caption, style="Caption")
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.keep_with_next = True
    body = doc.add_section(WD_SECTION.CONTINUOUS)
    body.left_margin = body.right_margin = Cm(2.0)
    body.top_margin, body.bottom_margin = Cm(2.15), Cm(2.0)
    body.header_distance = body.footer_distance = Cm(0.85)
    set_columns(body, 2)


def page(doc, title, level=1):
    doc.add_heading(title, level=level)


def main():
    comparisons = read_csv("E1-comparison.csv")
    locked = [r for r in comparisons if r["split"] == "locked_test"]
    coefficients = {(r["model"], r["feature"]): r for r in read_csv("E1-coefficients.csv")}
    path = {(r["model"], float(r["C"])): r for r in read_csv("E1-path.csv")}
    selected = next(r for r in read_csv("E2-cv-grid.csv") if r["selected"] == "1")
    outer = read_csv("E2-nested-folds.csv")
    outer_values = [float(r["outer_auc"]) for r in outer]
    outer_mean, outer_sd = mean(outer_values), stdev(outer_values)
    gap = float(selected["mean_auc"]) - outer_mean
    metric = read_csv("E3-metrics.csv")[0]
    intervals = {r["metric"]: r for r in read_csv("E3-bootstrap.csv")}
    calibration = read_csv("E3-calibration.csv")
    calib_summary = {r["model"]: r for r in calibration}
    medium = calib_summary["L2 C=1"]
    strong = calib_summary["L2 C=0.01"]
    medium_bin = next(r for r in calibration if r["model"] == "L2 C=0.01" and r["lower"] == "0.4")
    split = read_csv("split-summary.csv")
    train_nearly = next(r for r in comparisons if r["split"] == "train" and r["model"] == "Nearly unregularized")

    doc = Document()
    configure(doc)
    heading = doc.add_heading(TITLE, level=0)
    heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
    heading = doc.add_paragraph("健康大数据实践课程论文 ｜ 姓名：________________")
    heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
    abstract = doc.add_paragraph()
    run = abstract.add_run("摘　要：")
    run.bold = True
    run.font.name = "黑体"
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "黑体")
    abstract.add_run(
        "乳腺肿块分类模型的内部区分度常被用来判断其应用潜力，但高 AUC 并不能单独说明模型在新患者中的阈值错分和概率可靠性，重复使用同一数据选参和评价也可能高估表现。为评估正则化与验证策略对模型证据的影响，本研究基于威斯康星乳腺癌诊断数据，比较不同惩罚逻辑回归的系数与预测表现，采用嵌套交叉验证评价选模流程，并结合锁定测试集指标、Bootstrap 区间和折外校准分析进行综合评估。结果显示，模型简化后仍保持较强区分能力，但分类阈值和预测概率提供了 AUC 无法体现的信息，因此模型能否用于其他医院仍需独立人群验证。"
    )
    kw = doc.add_paragraph()
    key = kw.add_run("关键词：")
    key.bold = True
    key.font.name = "黑体"
    key._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "黑体")
    kw.add_run("正则化；逻辑回归；嵌套交叉验证；概率校准；WDBC")
    body_section = doc.add_section(WD_SECTION.CONTINUOUS)
    body_section.left_margin = body_section.right_margin = Cm(2.0)
    body_section.top_margin, body_section.bottom_margin = Cm(2.15), Cm(2.0)
    body_section.header_distance = body_section.footer_distance = Cm(0.85)
    cols = body_section._sectPr.find(qn("w:cols"))
    if cols is None:
        cols = OxmlElement("w:cols")
        body_section._sectPr.append(cols)
    cols.set(qn("w:num"), "2")
    cols.set(qn("w:space"), "425")
    cols.set(qn("w:sep"), "0")
    doc.add_heading("1　引言", 1)
    doc.add_paragraph(
        "乳腺肿块良恶性判断是临床诊断中的重要任务。基于细胞核形态测量值的分类模型，可学习特征组合与疾病类别之间的统计关系。逻辑回归能够输出预测概率，且模型参数可解释性强，因此常用于二分类研究。"
    )
    doc.add_paragraph(
        "当特征数量较多、特征间相关或样本量有限时，逻辑回归系数可能不稳定。模型区分能力也不等同于临床决策所需的概率准确性。因此，单一数据集上较高的内部 AUC，尚不足以说明模型适用于其他医院；还需考察正则化、验证流程及不同评价指标。"
    )
    doc.add_paragraph(
        "内部评价主要面临三个问题。第一，正则化会改变系数的稀疏程度和大小。若只报告 AUC，便难以判断系数简化是否伴随预测性能变化。第二，同一组交叉验证结果若同时用于选择超参数和报告性能，最高分会受到超参数选择带来的信息泄露影响，不能视为独立评价。第三，ROC-AUC 衡量排序能力，但不反映预设阈值下的错分类型，也不衡量预测概率与观察比例的一致性。本文据此比较系数变化、选参分数与嵌套外层分数，并补充阈值分类和校准评价。"
    )
    doc.add_paragraph(
        "本研究采用可复现的比较与评价流程，不提出新的学习算法。首先按类别分层并固定随机种子，划分训练集、验证集和锁定测试集；训练集与验证集构成开发集。随后将标准化和逻辑回归置于同一 Pipeline 中，保证每个拟合折独立估计预处理参数。研究进一步比较惩罚系数、普通与嵌套交叉验证分数，并通过锁定测试和折外预测评价阈值表现及校准。结果表明，正则化可减少非零系数，且高区分度仍需结合阈值表现和概率质量解读。现有结果来自单一数据集的内部评价，模型能否推广到其他医院仍需独立队列验证。"
    )

    page(doc, "2　材料与方法")
    doc.add_heading("2.1　数据来源、任务与划分", 2)
    doc.add_paragraph(
        "数据来自 UCI 乳腺癌 Wisconsin（Diagnostic）数据集，包含细针穿刺图像中提取的 30 项细胞核连续测量特征。"
        "本研究使用课程仓库归档的 569 条记录，其中恶性 212 条、良性 357 条；样本 ID 仅用于追踪，旧 split 字段不进入模型。"
        "恶性编码为 1。代码检查记录数、特征数、ID 唯一性、标签类别与特征有限值后，按固定随机种子 42 分层划分：训练集 341 条，验证集 114 条，"
        "锁定测试集 114 条；训练集与验证集合并形成 455 条开发集。E1 的路径分析使用训练集拟合、验证集观察；E2 与折外校准仅使用开发集；"
        "锁定测试集仅用于预先指定的固定模型评价。数据没有患者分组或中心字段，因此划分单位是记录，结果不构成独立医院外部验证。"
    )
    split_names = ("训练", "验证", "开发（训练加验证）", "锁定测试")
    table(doc, "表 1　WDBC 数据划分", ("用途", "样本数", "恶性", "良性"),
          [(name, r["n"], r["malignant"], r["benign"]) for name, r in zip(split_names, split)],
          "注：n 为记录数；开发集由训练集与验证集合并，仅用于模型选择和折外分析。")
    doc.add_heading("2.2　模型、预处理与评价", 2)
    doc.add_paragraph(
        "所有模型均由 StandardScaler 与 LogisticRegression 组成同一 Pipeline。每次拟合时，标准化均值和标准差只由当前训练折估计，并用于变换对应验证折或留出折。这样可避免验证数据参与预处理参数估计。分类器通过逻辑函数输出恶性概率。"
    )
    doc.add_paragraph(
        "L2 使用 LBFGS 求解，L1 与 Elastic Net 使用 SAGA。最大迭代次数为 10,000，随机种子为 42。正则化参数 C 与惩罚强度成反比，C 越小，惩罚越强。E1 预设近似无惩罚 L2、L1、L2 和 Elastic Net 四个模型；后三者的 C 均为 1，Elastic Net 的 L1 混合权重为 0.5。近似无惩罚模型的 C 设定如下。"
    )
    equation(doc, "c_near_unregularized")
    doc.add_paragraph("E2 搜索惩罚类型和 C，Elastic Net 混合权重固定为 0.5 [2,5]。")
    equation(doc, "standardize")
    doc.add_paragraph(
        "令 L(β) 表示训练样本的平均对数损失。模型分别采用 L1、L2 与 Elastic Net 惩罚，三种目标函数如下："
    )
    equation(doc, "loss")
    equation(doc, "objective_l1")
    equation(doc, "objective_l2")
    equation(doc, "objective_en")
    equation(doc, "probability")
    doc.add_paragraph(
        "E1 在 341 条训练记录上分别拟合四种预设模型，并保存 30 个标准化尺度系数。平均绝对系数用于概括系数整体幅度。非零系数按下式定义："
    )
    math_block(doc, _delim("|", msub(mr("β"), mr("j"))), mr(" > "), msup(mr("10"), mr("−6")))
    doc.add_paragraph(
        "各模型先在锁定测试集上产生概率，报告 ROC-AUC 及阈值 0.5 下的敏感度和特异度。随后对 L1 与 L2 分别按 C=0.001、0.003、0.01、0.03、0.1、0.3、1、3、10、100 扫描；"
        "扫描曲线以 log10(C) 为横轴。每个模型仍只用训练集拟合，记录非零系数数目，并在验证集计算 ROC-AUC，以观察惩罚强度变化与验证表现的关系。"
    )
    equation(doc, "logc")
    doc.add_paragraph(
        "E2 只使用 455 条开发记录。候选集合为三种惩罚（L1、L2、Elastic Net）与 C∈{0.01, 0.1, 1, 10} 的 12 种组合，评分指标为 ROC-AUC。"
        "普通五折使用分层、打乱且随机种子为 42 的 StratifiedKFold。每个候选配置在相同五个折上评估，记录平均 AUC 与折间样本标准差，并选择平均 AUC 最高者。"
        "该最高均值参与了配置选择，称为选参分数。其折间标准差描述同一候选配置在五个验证折上的分数波动。嵌套交叉验证复用同一组五折作为外层评价：每轮仅在外层训练部分内以四折分层交叉验证搜索 12 个配置，"
        "内层选择完成后由 GridSearchCV 在整个外层训练部分重新拟合最佳 Pipeline，再对从未参与该轮调参的外层留出折预测并计算 AUC。"
        "五个外层 AUC 的均值称为嵌套外层分数；其样本标准差反映选模流程在不同外层留出折上的表现波动。它与普通五折候选配置的折间标准差含义不同 [3]。"
    )
    equation(doc, "nested_select")
    equation(doc, "nested_mean")
    doc.add_paragraph(
        "E3 预先固定 L2（C=1），仅用 341 条训练记录拟合一次，并在锁定测试集输出恶性概率；概率不低于 0.5 判为恶性，随后由混淆矩阵计算 TP、FN、TN、FP、敏感度和特异度。"
        "为估计固定模型测试指标的抽样不确定性，以样本为单位对测试标签和相应预测概率成对有放回抽样，丢弃只含单一类别的重采样，直到取得 2,000 个有效样本；"
        "用经验分布的 2.5% 与 97.5% 分位数构造 AUC、敏感度、特异度及 Brier 分数的百分位数区间。此区间不包含重新训练模型的变异。"
        "另在开发集上用五折分层交叉验证生成三个模型（近似无惩罚 L2、L2 C=1、L2 C=0.01）的折外概率；每条记录的预测来自未使用该记录拟合的折模型。"
        "概率区间划为 [0,0.2)、[0.2,0.4)、[0.4,0.6)、[0.6,0.8)、[0.8,1] 五个等宽箱，逐箱计算平均预测概率、观察恶性比例与样本量，并汇报整体折外 AUC 与 Brier 分数 [4]。"
    )
    doc.add_paragraph(
        "ROC-AUC 用恶性类别的连续预测概率计算，衡量模型把恶性样本排在良性样本前面的能力。"
        "敏感度为 TP/(TP+FN)，特异度为 TN/(TN+FP)，均基于阈值 0.5 的混淆矩阵。"
    )
    equation(doc, "brier")
    equation(doc, "interval")

    page(doc, "3　结果")
    doc.add_heading("3.1　惩罚改变了系数结构与大小", 2)
    table(doc, "表 2　四种预设模型的锁定测试表现", ("模型", "非零数", "平均绝对系数", "ROC-AUC", "敏感度", "特异度"),
          [(MODEL_NAMES[r["model"]], r["nonzero"], number(r["mean_abs_coefficient"], 3),
            number(r["auc"]), percent(r["sensitivity"]), percent(r["specificity"])) for r in locked],
          "注：训练集 n=341，锁定测试集 n=114；敏感度和特异度按预测概率不低于 0.5 判为恶性计算。")
    fields = ("mean_radius", "worst_texture")
    table(doc, "表 3　两项特征的标准化尺度系数", ("模型", "平均半径", "最差纹理"),
          [(MODEL_NAMES[r["model"]], *(number(coefficients[r["model"], name]["coefficient"], 3)
                                       for name in fields)) for r in locked],
          "注：每个模型含 30 个标准化特征系数；系数表示条件关联，不作独立因果解释。")
    picture(doc, "figure-1-regularization", "图 1　正则化路径。拟合使用 341 条，验证 AUC 使用 114 条；横轴为对数 C。")
    weak = path["L1", .001]
    large = path["L1", 100.0]
    doc.add_paragraph(
        "表 2 汇报固定测试集表现，表 3 展示系数变化的例子。"
        "L1 将平均半径的系数压到零，同时保留了最差纹理。L2 保留两项系数，并将其缩至相对较小的量级。"
        f"近似无惩罚模型在训练集按 0.5 阈值正确判别了 {int(train_nearly['tp']) + int(train_nearly['tn'])}/341 条，"
        "提示此训练样本在该线性打分下可分，较弱惩罚允许系数变大。"
        f"图 1 显示，L1 在 C=0.001 时所有系数为零，验证 AUC 为 {number(weak['validation_auc'], 2)}；"
        f"到 C=100 时保留 {large['nonzero']} 项。三个正则化模型的测试 AUC 接近，"
        "其中 L1 在固定阈值下少检出一条恶性记录；本次描述性差异不足以判定某方法更稳健。"
    )

    page(doc, "3.2　选参分数与嵌套评价")
    picture(doc, "figure-2-cv-grid",
            "图 2　普通五折的 12 个候选配置。点为均值，误差线为折间样本标准差；空心圆标记被选配置。", 15.6)
    table(doc, "表 4　每个外层折的内层选择与外层表现", ("外层折", "选定惩罚", "选定 C", "外层 n", "ROC-AUC"),
          [(r["fold"], r["model"], f"{float(r['C']):g}", r["n_outer"], number(r["outer_auc"])) for r in outer],
          f"注：开发集 n=455；每个外层留出折 n=91。嵌套外层分数均值为 {number(outer_mean)}，外层折间样本标准差为 {number(outer_sd)}。")
    picture(doc, "figure-3-nested-flow",
            "图 3　一个外层折的数据流。外层留出样本在重拟合完成后进入预测与评分。", 14.8)
    doc.add_paragraph(
        f"普通五折选择 {selected['model']}、C={float(selected['C']):g}（图 2），选参分数为 {number(selected['mean_auc'])}，"
        f"该候选配置五个验证折的样本标准差为 {number(selected['sd_auc'])}。嵌套外层分数均值为 {number(outer_mean)}，"
        f"五个外层留出折之间的样本标准差为 {number(outer_sd)}；选参分数比外层均值高 {number(gap)}。"
        "表 4 显示五个外层折选择的配置各异，图 3 展示每折的数据流。两种分数用途不同：前者参与候选配置选择，后者评价包含调参步骤的流程。"
        "这些折间标准差各自描述其对应折分数的波动，不表示模型性能的置信区间。单次分数差也不能用于量化普遍的选择偏差。"
    )

    page(doc, "3.3　阈值表现、区间与概率校准")
    numbers = {"auc": ("ROC-AUC", "—", number),
               "sensitivity": ("敏感度", f"{metric['tp']}/{int(metric['tp']) + int(metric['fn'])}", percent),
               "specificity": ("特异度", f"{metric['tn']}/{int(metric['tn']) + int(metric['fp'])}", percent),
               "brier": ("Brier 分数", "—", number)}
    picture_wide_top(doc, "figure-4-calibration",
                     "图 4　开发集五折折外校准（n=455）。虚线为理想校准，标注为各非空箱记录数。")
    table(doc, "表 5　固定 L2 模型的锁定测试评价", ("指标", "分子/分母", "点估计", "95% Bootstrap 区间"),
          [(label, fraction, fmt(metric[key]), f"{fmt(intervals[key]['ci_low'])}–{fmt(intervals[key]['ci_high'])}")
           for key, (label, fraction, fmt) in numbers.items()],
          f"n={metric['n']}，恶性 {metric['positives']} 条。阈值 0.5 下 TP={metric['tp']}，FN={metric['fn']}，"
          f"TN={metric['tn']}，FP={metric['fp']}。区间基于 2,000 次有效成对重采样。")
    table(doc, "表 6　开发集折外概率的排序与误差", ("模型", "ROC-AUC", "Brier 分数"),
          [(name, number(r["auc"]), number(r["brier"]))
           for name, r in zip(("近似无惩罚", "L2 C=1", "L2 C=0.01"), calib_summary.values())],
          "注：各项指标基于开发集五折折外概率汇总（n=455）；校准分箱为五个等宽概率区间。")
    doc.add_paragraph(
        "表 5 汇报锁定测试集上的排序指标与阈值指标；图 4 和表 6 汇报开发集折外预测的校准和误差。"
        f"强惩罚模型在 0.4–0.6 箱的平均预测概率为 {percent(medium_bin['mean_probability'])}，"
        f"观察恶性比例为 {percent(medium_bin['observed_fraction'])}（{medium_bin['positives']}/{medium_bin['n']}）。"
        "其中间箱样本少，图形宜结合每箱样本量解读。E2 的折间标准差描述分数在五折之间的变化。"
        "Bootstrap 区间描述固定模型在当前测试样本上的抽样不确定性，不包含重新训练模型产生的变异。"
    )

    page(doc, "4　讨论")
    doc.add_heading("4.1　哪些实测结果改变了初始判断", 2)
    doc.add_paragraph(
        "E1 支持了对系数的预测。固定 C 时，L1 通过置零减少了非零系数，L2 主要缩小系数幅度，Elastic Net 的非零系数数量介于两者之间。"
        "E2 两种得分差距较小，但每个外层折选择的配置都有所不同。这使初步判断从关注分数是否下降，转向先说明得分评估的是候选配置还是选模流程。"
    )
    doc.add_paragraph(
        f"最改变初始判断的是 E3 的概率结果。C=0.01 的模型有 {number(strong['auc'])} 的折外 AUC，"
        f"其中间概率箱的观察比例与平均预测概率仍相差约 "
        f"{100 * (float(medium_bin['observed_fraction']) - float(medium_bin['mean_probability'])):.1f} 个百分点。"
        "因此，在考虑目标医院的评价时，应同时记录区分度、临床阈值下的错分以及预测概率与实际发生比例的对应关系。"
    )
    doc.add_heading("4.2　适用范围与局限", 2)
    doc.add_paragraph(
        "近似无惩罚模型在训练集上将两类样本完全分开，解释了极弱惩罚下系数偏大的现象。"
        "相关特征的入选和系数幅度还需要在其他样本上检验。锁定测试集上不同模型的 AUC 差异仅为描述性结果，不能据此直接判定模型优劣。"
        "固定模型的 Bootstrap 区间未计入重新训练的波动。部分校准箱样本较少，观察比例可能受少数记录影响。"
    )
    doc.add_paragraph(
        "WDBC 缺少可用的患者分组和中心信息，分析以记录为划分单位。现有结果来自固定内部划分及开发集交叉验证，"
        "另一家医院的人群构成、测量流程和阳性比例都可能不同。现有内部验证结果尚不足以证明模型能够推广至其他医院。"
    )

    page(doc, "4.3　Q4：面向新患者的一页验证方案", level=2)
    doc.add_paragraph(
        "任务设定　120 位患者、5,000 个测量特征，部分患者重复采样。目标是在预先确定的测量时点，"
        "用可获得的信息预测目标医院中新患者在指定时间窗口内的结局。纳入标准、预测时点、结局定义与重复测量汇总规则在分析前确定。"
    )
    table(doc, "患者级验证流程", ("阶段", "数据范围和操作"), [
        ("① 盘点患者和事件", "按患者 ID 分组。统计阳性、阴性患者数。根据少数类患者数从五折或更少折起步，检查每个内外层拟合折与评价折均有两类患者。"),
        ("② 分组嵌套交叉验证", "同一患者的全部记录始终在同一折。内层训练折依次拟合填补、标准化、特征筛选和正则化逻辑回归。惩罚、C 与筛选规模由内层选择。"),
        ("③ 选阈值并内部评价", "若需定阈值，只用外层训练患者的内层折外预测，按预设错误代价择阈值。重拟合后对外层留出患者打分。评价以预先定义的患者级预测为单位。"),
        ("④ 冻结并独立评价", "在全部开发患者上按既定流程重新选参和拟合，再固定字段、预处理、模型及阈值。用未参与开发的另一中心或后续时段患者队列评价。"),
        ("⑤ 报告并交代进度", "汇报队列规模和阳性数、ROC-AUC、混淆矩阵、敏感度与特异度、校准图、Brier 分数和区间。按患者重采样并保留其全部记录。缺少独立队列时仅报告内部证据。"),
    ])
    doc.add_heading("两项来自 WDBC 的具体证据", 2)
    doc.add_paragraph(
        f"① 选参分数为 {number(selected['mean_auc'])}，嵌套外层均值为 {number(outer_mean)}。"
        "本次差距较小，但外层折评价的是包含筛选和选参的流程。因此高维方案保留患者级外层评价，筛选与选择全部留在外层训练部分。"
    )
    doc.add_paragraph(
        f"② 两个 L2 模型的折外 AUC 为 {number(medium['auc'])} 和 {number(strong['auc'])}，Brier 分数却为 "
        f"{number(medium['brier'])} 和 {number(strong['brier'])}。因此新队列验证同时检查概率与观察比例，"
        "并保留冻结阈值下的漏判与误判统计。"
    )

    page(doc, "5　结论")
    doc.add_paragraph(
        "WDBC 的内部结果支持进一步评价正则化模型。迁移到另一家医院之前，仍需先固定预处理、模型与阈值，"
        "再用独立患者队列检查区分度、阈值下的错分和概率校准。"
    )
    doc.add_heading("参考文献", 1)
    for citation in (
        "[1] Wolberg W, Street N, Mangasarian O. Breast Cancer Wisconsin (Diagnostic). UCI Machine Learning Repository. doi:10.24432/C5DW2B.",
        "[2] Zou H, Hastie T. Regularization and variable selection via the elastic net. JRSS B. 2005;67:301–320. doi:10.1111/j.1467-9868.2005.00503.x.",
        "[3] Varma S, Simon R. Bias in error estimation when using cross-validation for model selection. BMC Bioinformatics. 2006;7:91. doi:10.1186/1471-2105-7-91.",
        "[4] Van Calster B, et al. Calibration: the Achilles heel of predictive analytics. BMC Med. 2019;17:230. doi:10.1186/s12916-019-1466-7.",
        "[5] scikit-learn 1.8 documentation. LogisticRegression and Pipeline. https://scikit-learn.org/1.8/",
    ):
        doc.add_paragraph(citation)
    apply_inline_math_and_code(doc)
    doc.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
