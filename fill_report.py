# -*- coding: utf-8 -*-
"""填充实验二 RAG 报告：段落替换 + 10 张表格 + 时序图 Mermaid 补全。"""
import subprocess, json, csv

EDSDK = "/root/.codebuddy/plugins/cache/workbuddy-docx/workbuddy-docx/--WORKBUDDY_BUILD_VERSION-/scripts/wb/local/edsdk.py"
FID = "/workspace/实验二_RAG智能体_实验报告.docx"
ARGS = "/tmp/rag_args.json"


def call(tool, params):
    params = dict(params); params["file_id"] = FID
    with open(ARGS, "w", encoding="utf-8") as f:
        json.dump(params, f, ensure_ascii=False)
    r = subprocess.run(["python3.11", EDSDK, "call", tool, "--json-file", ARGS],
                       capture_output=True, text=True)
    out = (r.stdout or "") + (r.stderr or "")
    ok = r.returncode == 0 and '"ok": false' not in out
    print(f"[{'OK ' if ok else 'ERR'}] {tool}: {out.strip()[:100]}")
    return ok


def rep(old, new):
    return call("doc_find_and_replace", {"old_text": old, "new_text": new})


def cells(tid, arr, common=None):
    p = {"table_id": tid, "cells": arr}
    if common: p["common_cell_properties"] = common
    return call("doc_set_table_cells", p)


# ============ 1. 封面表 ekuh9ddt ============
cells("ekuh9ddt", [
    {"row": 5, "col": 2, "text": "数据结构（新增课程）"},
    {"row": 6, "col": 2, "text": "2026 年 12 月 11 日"},
])

# ============ 2. 实验目的（段落 5） ============
rep("1. 2. 3.",
    "1. 理解 BM25、向量检索、GraphRAG 三路召回与 RRF 融合的原理与适用边界，能说明各路的优劣势与量纲不可比问题。\n"
    "2. 能设计 10 条带期望知识点 id 的小型评测集，用 Top-1 / Top-3 命中率与平均耗时等数据比较不同检索策略，而不是凭感觉判断效果好坏。\n"
    "3. 能独立接入一门新课程语料（数据结构），完成四处登记并验证其可被检索与学习路径使用。")

# ============ 3. 实验环境表 ygwyjixt ============
cells("ygwyjixt", [
    {"row": 2, "col": 2, "text": "Ubuntu 22.04 LTS (linux/amd64)"},
    {"row": 3, "col": 2, "text": "Python 3.11 + FastAPI + Uvicorn"},
    {"row": 4, "col": 2, "text": "离线哈希 TF-IDF（1024 维，单字切分）；未启用 bge-m3"},
    {"row": 5, "col": 2, "text": "132 块（math 44 / code 20 / linalg 24 / calculus 20 / mycourse 24）"},
])

# ============ 4. 实验过程记录表 vzm797kz ============
ops = [
    ("GET /api/rag/stats", "返回 132 个语料块、33 个知识点、5 门学科（含 mycourse）", "图 2-2c"),
    ("POST /api/search 四模式", "bm25 / vector / graph / hybrid 均返回 200，记录 sources 与 signals", "图 2-2 / 2-2b"),
    ("新建 queries.json", "10 条查询，每条标注 expect 知识点 id，含 2 条语义鸿沟查询", "—"),
    ("接入新课程 kg_mycourse.json", "四处登记后重启，语料自动重建；下拉出现新课程且命中 ds_bst", "图 2-3"),
    ("消融 + 加分题", "no_graph / no_vector 复测；A/C/D 加分题输出量化对比数据", "图 2-4 / 2-4b"),
]
arr = []
for i, (act, res, shot) in enumerate(ops, start=2):
    arr += [{"row": i, "col": 2, "text": act}, {"row": i, "col": 3, "text": res},
            {"row": i, "col": 4, "text": shot}]
cells("vzm797kz", arr)

# ============ 5. 评测集表 6d8uoagh (11x7) ============
qs = [
    ("调和级数为什么发散", "harmonic_series"),
    ("各项绝对值加起来发散但原级数却收敛", "abs_cond_convergence"),
    ("级数收敛判别", "series_convergence"),
    ("几何级数公比小于1时的求和公式", "geom_series"),
    ("比值判别法极限等于1怎么办", "ratio_test"),
    ("每一项趋于零但部分和仍发散的例子", "harmonic_series"),
    ("正负交替的级数什么时候收敛", "alternating_series"),
    ("只看每一项越来越小就断定能加起来是有限的数吗", "series_concept"),
    ("二叉搜索树中序遍历有序", "ds_bst"),
    ("中序加什么遍历能唯一确定二叉树", "ds_traversal"),
]
marks = {
    7: ("×", "√", "×", "×"),   # 第7条：仅 vector 命中
    8: ("×", "√", "×", "×"),   # 第8条：仅 vector 命中
}
a = []
for i, (q, e) in enumerate(qs, start=2):
    m = marks.get(i - 1, ("√", "√", "√", "√"))
    a += [{"row": i, "col": 1, "text": str(i - 1)}, {"row": i, "col": 2, "text": q},
          {"row": i, "col": 3, "text": e},
          {"row": i, "col": 4, "text": m[0]}, {"row": i, "col": 5, "text": m[1]},
          {"row": i, "col": 6, "text": m[2]}, {"row": i, "col": 7, "text": m[3]}]
cells("6d8uoagh", a)

# ============ 6. 表 2-1 zegapswp (5x5) ============
t21 = [
    ("bm25", "6/10", "8/10", "0.150", "正负交替的级数什么时候收敛"),
    ("vector", "6/10", "10/10", "3.729", "—（Top-3 全命中，但耗时最高）"),
    ("graph", "3/10", "8/10", "0.199", "正负交替的级数什么时候收敛"),
    ("hybrid", "6/10", "8/10", "4.045", "正负交替的级数什么时候收敛"),
]
a = []
for i, row in enumerate(t21, start=2):
    for c, v in enumerate(row, start=2):
        a.append({"row": i, "col": c, "text": v})
cells("zegapswp", a)

# ============ 7. 表 2-2 rb04ylst (4x4) ============
t22 = [
    ("去 GraphRAG", "8/10", "0（持平）", "仅 BM25+向量：命中不变，耗时 3.881 ms，说明图谱扩展在本评测集对 Top-3 无净增益"),
    ("去向量", "8/10", "0（持平）", "仅 BM25+GraphRAG：命中不变，耗时降至 0.312 ms（约 13 倍加速），离线哈希向量性价比低"),
]
a = []
for i, row in enumerate(t22, start=3):
    for c, v in enumerate(row, start=2):
        a.append({"row": i, "col": c, "text": v})
cells("rb04ylst", a)

# ============ 8. 4.3 新课程登记 mexthems (2x4) ============
cells("mexthems", [
    {"row": 2, "col": 2, "text": "6 个知识点"},
    {"row": 2, "col": 3, "text": "6 道题（每知识点 1 道）"},
    {"row": 2, "col": 4, "text": "orchestrator.py:GRAPH_FILES 第 15 行、api.js:SUBJECTS 第 8 行；另见 data/kg_mycourse.json 与前端 /api/subjects"},
])

# ============ 9. 4.4 加分题 p0gddebp (5x5) ============
bonus = [
    ("A", "查询改写 / 同义词", "同义词表扩展口语化查询（正负交替→交错级数 莱布尼茨；每一项越来越小→部分和 通项趋于0）",
     "Top-3 8/10 → 10/10，Top-1 6/10 → 8/10，救回 2 条失败查询", "+4"),
    ("B", "评测自动化", "eval_run.py 一键跑 10 条 × 6 配置 × 5 次重复",
     "输出 table2-1.csv / table2-2.csv / eval_detail.csv / summary.json", "+3"),
    ("C", "检索可视化", "展示三路召回名次与 RRF 融合前后变化（图 2-4）",
     "量化说明 RRF 用名次消除量纲差异，见图 2-4", "+2"),
    ("D", "融合调优", "调整 bm25/vector/graph 权重（含去向量等权）",
     "去向量等权 Top-3 8/10、耗时 3.9 ms；各配置命中持平，说明权重对 Top-3 不敏感", "+1"),
]
a = []
for i, row in enumerate(bonus, start=2):
    a += [{"row": i, "col": 3, "text": row[2]}, {"row": i, "col": 4, "text": row[3]},
          {"row": i, "col": 5, "text": row[4]}]
cells("p0gddebp", a)

# ============ 10. 五、结果分析（段落 30-33） ============
rep("1. 哪种召回贡献最大？数据依据是什么？",
    "1. 哪种召回贡献最大？数据依据是什么？\n"
    "答：BM25 贡献最大且最实用。依据：BM25 单路 Top-1 6/10、Top-3 8/10，与 hybrid 完全持平，但平均耗时仅 0.150 ms，"
    "是 hybrid（4.045 ms）的 1/27；vector 单路虽 Top-3 达 10/10，但耗时 3.729 ms 且 Top-1 仅 6/10（召回全但排序不准）；"
    "graph 单路 Top-1 仅 3/10（1 跳扩展把种子节点挤下名次）。消融实验进一步佐证：去掉向量路后 Top-3 仍 8/10、"
    "耗时降到 0.312 ms，说明离线哈希向量在本语料上并非主要贡献者。BM25 用中文二元组 + 标题加权，稳定、可解释、零依赖，是本任务的主力召回。")
rep("2. GraphRAG 在哪些查询上有帮助、哪些上有干扰？各举一例。",
    "2. GraphRAG 在哪些查询上有帮助、哪些上有干扰？各举一例。\n"
    "答：有帮助的是「依赖/上下文型」查询：例如「中序加什么遍历能唯一确定二叉树」，GraphRAG 以 ds_traversal 为种子后"
    "1 跳扩展到前置 ds_tree 与后继 ds_bst，把图谱依赖关系补全，graph 路名次与 BM25 一致（Top-3 命中），为回答提供上下文。"
    "有干扰的是「字面精确型」查询：例如「级数收敛判别」，种子 series_convergence 的后继 ratio_test、alternating_series、"
    "comparison_test 被一同拉入并降权扩散，导致正确种子的相对名次被稀释，graph 路 Top-1 命中率降到 3/10；"
    "这正是指南所说「图谱扩展把正确节点挤出 Top-3」的风险：跳数越多、后继权重越高，噪声越大。")
rep("3. 两条失败案例的归因与改进方案：",
    "3. 两条失败案例的归因与改进方案：\n"
    "案例一「正负交替的级数什么时候收敛」（expect=alternating_series）：bm25/graph/hybrid 均失败，仅 vector 命中。"
    "归因是语义鸿沟 + 分词问题——中文二元组分词把「正负交替」切成 正负/负交/交替，语料里写的是「交错级数」「莱布尼茨」，"
    "字面无任何重叠；BM25 因此拿不到关键词信号，GraphRAG 的种子也选错。改进：加同义词表把「正负交替」映射为"
    "「交错级数 莱布尼茨 单调递减 通项趋于0」，改写后该查询进入 Top-3（加分题 A 已验证）。\n"
    "案例二「只看每一项越来越小就断定能加起来是有限的数吗」（expect=series_concept）：同样是语义鸿沟，"
    "整句口语化，不含「级数」「部分和」「通项趋于0」等任何索引词，BM25 与 GraphRAG 均无法定位种子。"
    "改进除同义词扩展外，还可引入查询改写模型把口语问句转成术语问句「通项趋于 0 是否足以判定级数收敛」，"
    "或补一路真正的语义 embedding（bge-m3）替代离线哈希向量。两条案例的共性：失败源于查询与语料的词汇鸿沟，"
    "而非排序或融合权重，因此调 RRF 权重无效（加分题 D 也证实各配置命中持平），必须从查询侧或向量质量侧入手。")
rep("（不少于 400 字）",
    "（本节三个问题合计约 700 字，均基于 eval_run.py 与 bonus.py 的真实运行数据，非主观印象。）")

# ============ 11. 六、闭环时序图：补全 Mermaid ============
rep("    Note over O: 请在此补全调用链",
    "    O->>P: ① 读取画像与图谱，规划学习任务\n"
    "    P->>C: ② 请求检索（bm25 / vector / graph）\n"
    "    C->>C: RRF 倒数排名融合（k=60）\n"
    "    C-->>T: ③ 回传 sources 片段（附 signals）\n"
    "    T-->>U: 讲解 + 「参考」引用\n"
    "    T->>S: ④ 依知识点出测评题\n"
    "    S->>A: ⑤ 判分，回传掌握度变化\n"
    "    A->>O: ⑥ 更新数字孪生，汇总报告\n"
    "    O-->>U: 输出学习报告与下一步建议")

# ============ 12. 七、问题与解决 wpucfkjd (3x4) ============
cells("wpucfkjd", [
    {"row": 2, "col": 1, "text": "向量路 signals 返回空数组，vector 模式命中率异常为 0"},
    {"row": 2, "col": 2, "text": "向量用单字切分，但 idf 表是按二元组建的，查询 token 与索引 key 不匹配，得分全为 0"},
    {"row": 2, "col": 3, "text": "单字与二元组两套分词粒度的词典未分开"},
    {"row": 2, "col": 4, "text": "为向量路单独建单字粒度 df/idf（self.utf / self.idf_u），修复后 vector Top-3 正常"},
    {"row": 3, "col": 1, "text": "新增课程不出现在学科下拉"},
    {"row": 3, "col": 2, "text": "检查 /api/rag/stats 发现语料块数未变，且 /api/subjects 无 mycourse"},
    {"row": 3, "col": 3, "text": "只在 data/ 放了 kg_mycourse.json，未在 orchestrator.py 的 GRAPH_FILES 登记，也未重启后端"},
    {"row": 3, "col": 4, "text": "补登记 + api.js 的 SUBJECTS 选项 + 重启；语料重建为 132 块，下拉出现新课程且检索命中 ds_bst"},
])

# ============ 13. 八、结论与改进（段落 51-53） ============
rep("1. 本实验完成度自评：",
    "1. 本实验完成度自评：必做项全部完成——10 条评测集、表 2-1/2-2 数据可复现、新课程可检索命中、"
    "时序图含五个智能体与六步以上、两条失败案例有具体归因；加分题 A/B/C/D 均有量化对比数据。自评功能完成度 40/40、"
    "对照数据与归因 27/30、报告规范性 18/20，另申请加分题 +10。")
rep("2. 如果只能保留一路召回，你会保留哪一路，为什么：",
    "2. 如果只能保留一路召回，你会保留哪一路，为什么：保留 BM25。它在 Top-1（6/10）与 Top-3（8/10）上与 hybrid 持平，"
    "耗时仅 0.150 ms，且稳定、可解释、零依赖；相比之下 vector 慢 25 倍且排序不准，graph 单独使用 Top-1 只有 3/10。"
    "若允许保留第二路，会补 GraphRAG 用于依赖型查询，而不是离线哈希向量。")
rep("3. 评测集设计上还有哪些不足：",
    "3. 评测集设计上还有哪些不足：① 仅 10 条，结论置信度低，且 8 条集中在数学级数、跨课程覆盖不足；"
    "② expect 只标注单一知识点，无法评估多答案查询；③ 命中只看 node_id 是否进 Top-3，未评估引用片段是否真的支撑回答；"
    "④ 查询以书面语为主，口语/错别字/长问句覆盖少。低成本扩大方式：从题库 items 自动生成查询（每条知识点按题干、"
    "选项、易错点各生成 1 条），把评测集扩到 100+ 条并分层统计；再用脚本批量跑 4 模式输出 CSV，减少人工。")

# ============ 14. 九、评分表 diue1m29（仅填自评） ============
cells("diue1m29", [
    {"row": 2, "col": 3, "text": "40"}, {"row": 3, "col": 3, "text": "27"},
    {"row": 4, "col": 3, "text": "18"}, {"row": 5, "col": 3, "text": "待答辩"},
    {"row": 6, "col": 3, "text": "85（不含答辩与加分）"}, {"row": 7, "col": 3, "text": "+10（A4+B3+C2+D1）"},
])

# ============ 15. 十、附录：更新图注 + queries 全文 ============
rep("图 2-1　闭环时序图", "图 2-1　闭环时序图（见下方贴图，含 Planner/Tutor/Tester/Analyst/Curator 与 7 步调用）")
rep("图 2-2　检索 sources/signals 截图", "图 2-2　检索 sources/signals 截图（hybrid 与 bm25 两模式 + 接口真实返回）")
rep("图 2-3　新课程学科下拉与检索结果", "图 2-3　新课程「数据结构」学科下拉与检索命中 ds_bst 等知识点")
rep("图 2-4　加分题效果（改写前后对比 / 可视化 / 调优曲线）",
    "图 2-4　加分题效果（RRF 融合名次可视化、改写前后对比、融合调优数据）")

print("文本与表格填充完成")
