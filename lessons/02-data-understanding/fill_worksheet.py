from pathlib import Path

from docx import Document
from docx.enum.text import WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor


SOURCE = Path(__file__).resolve().parent / "v2_pbl-data-types-student-worksheet.docx"
OUTPUT = Path(__file__).resolve().parent / "v2_pbl-data-types-student-worksheet-completed.docx"

ANSWER_COLOR = RGBColor(31, 78, 121)
ANSWER_FONT = "Microsoft YaHei"


def style_run(run, size=10.5, bold=False):
    run.font.name = ANSWER_FONT
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), ANSWER_FONT)
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = ANSWER_COLOR


def set_answer_paragraph(paragraph, text):
    paragraph.clear()
    if text:
        run = paragraph.add_run(text)
        style_run(run)
    paragraph.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    paragraph.paragraph_format.space_after = Pt(2)


def fill_answer_lines(doc, prompt_text, answers, expected_lines):
    paragraphs = doc.paragraphs
    prompt_index = next(i for i, p in enumerate(paragraphs) if prompt_text in p.text)
    blanks = []
    for paragraph in paragraphs[prompt_index + 1 :]:
        if paragraph.text.strip().startswith("___"):
            blanks.append(paragraph)
            if len(blanks) == expected_lines:
                break
        elif blanks:
            break
    if len(blanks) != expected_lines:
        raise ValueError(f"{prompt_text}: expected {expected_lines} answer lines, found {len(blanks)}")
    if len(answers) > expected_lines:
        raise ValueError(f"{prompt_text}: too many answers")
    for index, paragraph in enumerate(blanks):
        set_answer_paragraph(paragraph, answers[index] if index < len(answers) else "")


def set_cell(cell, text, size=9.0):
    cell.text = ""
    paragraph = cell.paragraphs[0]
    run = paragraph.add_run(text)
    style_run(run, size=size)
    paragraph.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    paragraph.paragraph_format.space_after = Pt(0)


def fill_table_row(table, row_index, values, size=9.0):
    if len(values) != len(table.rows[row_index].cells) - 1:
        raise ValueError(f"table row {row_index}: value count mismatch")
    for cell, value in zip(table.rows[row_index].cells[1:], values):
        set_cell(cell, value, size=size)


doc = Document(SOURCE)

# 第一阶段的个人判断，只使用启动阶段允许查看的材料来表述。
fill_answer_lines(
    doc,
    "初步选择：",
    [
        "① 初步选择C：在字段含义和中心可比性核实前，只限制性使用有依据的字段。",
        "② 表A1中的胸痛1至4和灌注3、6、7看起来是编码，不能按普通数量直接平均。",
        "③ 我最没把握的是四个中心是否采用同一编码和测量流程，这会决定能否改选B。",
    ],
    4,
)

variable_rows = [
    ("标识符；元数据", "不宜", "不宜", "不宜", "不宜"),
    ("名义多分类；来源元数据", "不宜", "可", "需指示变量", "不宜"),
    ("连续量（整数年记录）；特征", "可", "不宜", "数值预测", "有条件"),
    ("二分类；特征", "可（1的比例）", "可", "数值预测（0/1）", "不宜"),
    ("名义多分类；特征", "不宜", "可", "需指示变量", "不宜"),
    ("连续量；特征", "有条件", "不宜", "数值预测", "有条件"),
    ("连续量；特征", "有条件", "不宜", "数值预测", "有条件"),
    ("二分类；特征", "可（1的比例）", "可", "数值预测（0/1）", "不宜"),
    ("名义多分类；特征", "不宜", "可", "需指示变量", "不宜"),
    ("连续量；特征", "可", "不宜", "数值预测", "有条件"),
    ("二分类；特征", "可（1的比例）", "可", "数值预测（0/1）", "不宜"),
    ("连续量；特征", "有条件", "不宜", "数值预测", "有条件"),
    ("有序类别；特征", "不宜", "可", "需指示变量", "不宜"),
    ("离散计数0至3；特征", "有条件", "有条件", "数值预测（需检验趋势）", "有条件"),
    ("名义多分类；特征", "不宜", "可", "需指示变量", "不宜"),
    ("多分类标签；派生二分类结局", "不宜", "有条件", "结局（0与大于0）", "不宜"),
]
for row_index, values in enumerate(variable_rows, start=1):
    fill_table_row(doc.tables[4], row_index, values, size=8.0)

three_w_rows = [
    (
        "一行应是一条观察记录，编号只是标识。",
        "920条记录是否对应920名独立患者。",
        "查R1和UCI Dataset Information，寻找中心记录数、编号生成方式和患者链接资料。",
    ),
    (
        "写成数字的字段不一定是可计算的数量。",
        "胸痛、ST斜率和num的编号是否具有顺序或等距含义。",
        "查R2、R3、表B1和UCI变量字典，用实际取值判断均值、卡方和Logistic角色。",
    ),
    (
        "四中心数据可能存在缺失和来源差异。",
        "各中心缺失、零值、类别比例和测量流程有多大差别。",
        "查R4及分中心质量表，比较缺失比例、可疑零值和num>0比例，并索要采样与校准资料。",
    ),
]
for row_index, values in enumerate(three_w_rows, start=1):
    fill_table_row(doc.tables[5], row_index, values, size=8.2)

fill_answer_lines(
    doc,
    "个人追问：",
    [
        "问题：cp的1至4只是四种胸痛标签，还是具有由轻到重的统一顺序？",
        "可接受的回答资料：UCI官方变量字典加四中心共同的数据采集表，明确每个编码的定义。",
        "若各中心定义不同，还需要中心间编码映射和变更记录。",
    ],
    3,
)

fill_answer_lines(
    doc,
    "课堂退出条：",
    [
        "当前选项：C，因为表中的数字同时包含数量、类别编码和标识符，暂不能全部按原值合并。",
        "最可能改变选择的证据：四中心共享同一字典、测量流程和足够完整的数据。",
        "课后第一项行动：查表A2、表B1和UCI字典，先确认记录对象与编码。",
        "我将更新总答案追踪表第0行和第1行。",
    ],
    4,
)

tracking_rows = [
    (
        "选C：只使用语义明确、质量可核实的中心或字段。",
        "表A2、B1、C1、C2、D1",
        "若共同编码、零值含义、采样和测量流程均被证实一致，且各中心保留量足够，可考虑B。",
        "最终 Q6",
    ),
    (
        "把920行表述为四中心历史处理文件中的记录，不直接称为920名独立患者。",
        "表A2：303+294+123+200；无跨中心身份表",
        "获得患者链接表、重复记录规则和原始ID后，重新确定独立样本数。",
        "Q1",
    ),
    (
        "数量字段保留单位；cp、restecg、slope、thal用指示变量；num先派生0与大于0。",
        "表B1、B2；R1",
        "若统一临床定义证明num等级有序且间距有依据，再考虑有序模型，仍不直接求均值。",
        "Q2",
    ),
    (
        "描述数量分布和分类频数；候选卡方与二分类Logistic须满足独立性、时点和频数条件。",
        "表B3；R2、R3",
        "若存在同人重复、稀疏单元或预测变量在结局后取得，则改方法或放弃该问题。",
        "Q3",
    ),
    (
        "优先核实Switzerland胆固醇全为0及VA的零值和缺失，再判断是否合并。",
        "表C1、C2；1759个缺失单元",
        "若0被证实是真实测量且流程一致，处理可放宽；若是未知哨兵值则限制或暂停。",
        "Q4",
    ),
    (
        "不做全字段完整病例删除；零值核实后再重编码；必要时仅对训练集数量特征标准化。",
        "表D1、D2、C1",
        "无法取得代码本、原始核查记录，或清洗后中心覆盖不足时，停止四中心合并。",
        "Q5",
    ),
    (
        "高维是样本乘特征的整体结构，不是单列类型；本表仅回答基线临床记录问题。",
        "表D3；R6",
        "只有补充事件时间、患者或供者ID、原始细胞或影像矩阵及批次资料后才扩展问题。",
        "Q6",
    ),
]
for row_index, values in enumerate(tracking_rows, start=1):
    fill_table_row(doc.tables[6], row_index, values, size=7.6)

fill_answer_lines(
    doc,
    "数据身份卡：",
    [
        "来源：UCI Heart Disease，DOI 10.24432/C52P4X，许可CC BY 4.0。",
        "样本范围：四个processed文件共920条记录，Cleveland 303、Hungary 294、Switzerland 123、VA 200。",
        "字段结构：13个候选特征、1个原始结局num、1个中心元数据site和1个教学编号，共16列。",
        "研究角色：num是结局标签；site与record_id是元数据，不应作为普通生理特征。",
        "920是记录总数，不等于独立患者总数，因为编号是中心内行号且没有跨中心患者链接表。",
    ],
    6,
)

fill_answer_lines(
    doc,
    "来源核对：",
    [
        "网页摘要中的303对应Cleveland数据；920对应四个processed文件按行合并后的全部记录。",
        "来源记录还应写明四个文件名、版本、合并顺序、问号转空缺及site和record_id的生成规则。",
        "因此不能据网页303直接解释四中心总体，也不能按A原样合并；在身份和来源核实前选择C更稳妥。",
    ],
    3,
)

fill_answer_lines(
    doc,
    "类型复核：",
    [
        "ca=3 — 表示3条显影的主要血管，是离散计数 — 不能解释为疾病第3期。",
        "cp=4 — 表示无症状这一胸痛类别，是名义分类 — 不能说它比cp=2严重一倍。",
        "thal=7 — 表示可逆缺损，是名义分类 — 编号不能直接求平均，也不能当连续变量。",
    ],
    4,
)

fill_answer_lines(
    doc,
    "顺序核查：",
    [
        "不能直接把num的0至4当成统一且等距的疾病分期；表B1只支持0与大于0的比较，各中心标签范围也不同。",
        "即使以后证实等级有序，没有相邻等级间距相等的依据时，原编号平均值仍不宜解释。",
        "需要四中心统一的临床诊断标准、每个num值的定义及编码版本，才能确认顺序和跨中心可比性。",
    ],
    4,
)

fill_answer_lines(
    doc,
    "均值与列联表：",
    [
        "年龄平均值表示有记录者的平均年龄，单位是年，但还应同时报告样本数和分布。",
        "胸痛编号平均值没有稳定医学含义，因为1至4是可任意重命名的类别标签。",
        "把num>0编码为1、num=0编码为0后，0/1平均值等于阳性比例，本表为509/920=55.3%。",
        "表B3比较胸痛类别与num二分类；做卡方前还需核实记录相互独立、类别互斥且期望频数足够。",
    ],
    5,
)

fill_answer_lines(
    doc,
    "模型角色：",
    [
        "结局：Y=1表示num>0，Y=0表示num=0。",
        "数值预测变量：age，可连续进入模型，但应检查非线性关系。",
        "分类预测变量：cp，应建立指示变量，不能把1至4当作等距数值。",
        "不应作为预测变量：原始num，因为它定义了结局，放入模型会造成结果泄漏。",
    ],
    5,
)

quality_rows = [
    (
        "13个特征有1759/11960个空缺，且分中心差异明显（图C1）。",
        "直接删除会改变中心构成并缩小可描述人群。",
        "索要采集表、缺失原因和各中心字段可用时间。",
    ),
    (
        "Switzerland胆固醇123条全为0，VA胆固醇49条为0且血压有1条0；胆固醇最大603（表C1）。",
        "把哨兵值当真实值会偏移均值和模型；极端值真假当前不可判定。",
        "查代码本、原始记录、单位、复测和录入核查。",
    ),
    (
        "中心阳性比例36.1%至93.5%，缺失和零值模式也不同（表C1、C2）。",
        "合并后可能把采样或技术来源差异误当疾病关联。",
        "核对纳入标准、年份、仪器、处理流程和共同标准样本。",
    ),
    (
        "全表num>0为55.3%，Switzerland为93.5%，五分类中num=4仅28条（表C2）。",
        "性能、基线比例和结论取决于二分类、五分类及目标中心。",
        "先定义目标人群和结局口径，并按中心报告与验证。",
    ),
    (
        "14个临床字段有2条额外完全重复记录；没有身份链接、复测或校准资料。",
        "独立性、重复患者和测量误差当前不可判定。",
        "索要患者链接表、源ID、去重规则、校准与复测记录。",
    ),
]
for row_index, values in enumerate(quality_rows, start=1):
    fill_table_row(doc.tables[14], row_index, values, size=7.8)

fill_answer_lines(
    doc,
    "分组比较：",
    [
        "全表二分类阳性为509/920=55.3%，整体并非极端偏向某一类。",
        "Switzerland阳性为115/123=93.5%，该中心几乎没有阴性记录。",
        "原始0至4频数为411、265、109、107、28；五分类的稀少类别与二分类不同，所以不平衡必须说明结局口径和中心范围。",
    ],
    4,
)

fill_answer_lines(
    doc,
    "筛选后果：",
    [
        "完整记录共299条，其中Cleveland为297条，占297/299=99.3%。",
        "原表Cleveland只占303/920=32.9%，完整病例删除会把四中心任务几乎变成Cleveland单中心分析。",
        "这不足以代表四中心，但支持选项C：按研究问题保留有依据的中心和字段，并说明限制，而不是全字段整行删除。",
    ],
    4,
)

operation_rows = [
    "不作为主方案：只剩299条且99.3%来自Cleveland；若目标仍是四中心描述，应停止这种删除。",
    "先核实再决定：仅在代码本或原始记录证明0是缺失哨兵时改为空缺；无法确认则限制该中心字段。",
    "不采用：cp、restecg、slope、thal按指示变量保留类别；只有有依据的顺序模型才使用顺序信息。",
    "有条件采用：只对单位明确的数量特征在训练集拟合参数；零值、缺失和中心差异未解决前不标准化掩盖问题。",
]
for row_index, value in enumerate(operation_rows, start=1):
    set_cell(doc.tables[18].rows[row_index].cells[1], value, size=8.3)

fill_answer_lines(
    doc,
    "尺度复核：",
    [
        "年龄z=(63-54.439)/9.024=0.95，与表D2的0.949一致。",
        "把cp从1、2、3、4改成10、20、40、80会改变编号的算术均值，但四种胸痛类别及每类人数没有改变。",
        "标准化只在方法需要时用于真正的数量特征；分类编号、记录编号和结局标签不因此变成数量。",
        "应先划分训练集，再用训练集估计均值和标准差；胆固醇与血压零值含义未核实前停止相关变换。",
    ],
    4,
)

new_data_rows = [
    (
        "生存时间加事件状态；患者×时间记录",
        "患者ID、起点、事件日期或删失日期",
        "不能；缺少随访时间和事件状态",
    ),
    (
        "病期为有序类别；突变数为离散计数",
        "病期定义、样本ID和计数方法",
        "不能；num不是已核实统一分期且无突变数",
    ),
    (
        "300个细胞×20000个基因",
        "供者ID、测序批次和细胞质控信息",
        "不能；没有细胞×基因矩阵",
    ),
    (
        "40张图像×4096个像素",
        "受试者ID、采集设备、时间和图像链接",
        "不能；没有图像或像素特征",
    ),
]
for row_index, values in enumerate(new_data_rows, start=1):
    fill_table_row(doc.tables[19], row_index, values, size=8.0)

fill_answer_lines(
    doc,
    "技术来源比较：",
    [
        "仪器甲均值为100，仪器乙均值为120，同一标准样本的均值差为20个单位。",
        "共同标准样本控制了样本差异，因此支持系统仪器偏移；表C2的中心阳性比例差还混合了患者构成、采样和诊断流程。",
        "仍需核对仪器单位、校准记录、测试顺序和多批标准样本；这些资料不足时只能怀疑批次效应，不能断言成因。",
    ],
    4,
)

fill_answer_lines(
    doc,
    "来源证据卡（10分钟）：",
    [
        "具体说法：StandardScaler通过减去均值并除以标准差进行标准化，而且对异常值敏感。",
        "来源：scikit-learn StandardScaler官方说明，https://scikit-learn.org/stable/modules/generated/sklearn.preprocessing.StandardScaler.html，访问日期2026-09-16。",
        "本地证据：表D2把Cleveland第1条年龄63岁转换为0.949；表C1又显示部分中心存在大量可疑零值。",
        "核查结果：公式可以改变尺度，但均值和标准差会受异常值或哨兵零值影响，也不会修复缺失和中心差异。",
        "修正说法：先核实单位、零值和缺失，再划分数据，并只用训练集对需要的数量特征估计标准化参数。",
    ],
    6,
)

recommendation = (
    "我最终选择C：只使用语义明确、质量证据足够的中心和字段，不直接合并四中心全部记录。"
    "该表描述四个中心历史处理文件中的920条记录，不能证明它们是920名独立患者，也不能代表当前一般人群。"
    "年龄、血压、胆固醇和最大心率在核实单位、缺失和零值后可作数量变量；胸痛、心电图、ST斜率和灌注结果应按分类变量编码。"
    "若区分num=0与num>0，可考虑列联表和二分类Logistic回归，但须核实观察独立性、变量取得时点和频数条件。"
    "13个特征共有1759个空缺，Switzerland胆固醇123条全为0，各中心阳性比例为36.1%至93.5%，不支持原样合并。"
    "删除全部缺失行只剩299条，其中297条来自Cleveland，会改变研究对象。"
    "继续使用前应核对代码本、零值含义、中心采样和测量流程、患者身份链接，并按中心报告。"
    "该表没有随访时间和事件状态，不能回答生存或复发时间问题。"
    "若无法确认零值含义和中心编码一致性，或清洗后某中心没有足够记录，应停止四中心合并分析。"
)
if not 300 <= len(recommendation) <= 450:
    raise ValueError(f"recommendation length is {len(recommendation)}, expected 300-450")

fill_answer_lines(doc, "数据使用建议书（20分钟）：", [recommendation], 15)

# 第三阶段要求翻转课堂现场填写，原有横线保留。
doc.core_properties.title = "理解数据 第2课学生个人探究工作单 完成版"
doc.core_properties.subject = "UCI四中心心脏病数据使用建议"
doc.save(OUTPUT)
print(f"saved={OUTPUT}")
print(f"recommendation_chars={len(recommendation)}")
