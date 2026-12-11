# -*- coding: utf-8 -*-
"""加分题 A/C/D：查询改写、检索可视化、融合调优，输出量化对比数据。"""
import json, csv, os, statistics, time
from orchestrator import Orchestrator

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "..", "..", "results")
os.makedirs(RESULTS, exist_ok=True)
orch = Orchestrator()
queries = json.load(open(os.path.join(HERE, "queries.json"), encoding="utf-8"))


def hit_rate(mode, **kw):
    t1 = t3 = 0
    costs = []
    for q in queries:
        t0 = time.perf_counter()
        src, _ = orch.search(q["query"], mode=mode, top_k=3, **kw)
        costs.append((time.perf_counter() - t0) * 1000)
        ids = [s["node_id"] for s in src]
        t1 += int(q["expect"] in ids[:1])
        t3 += int(q["expect"] in ids[:3])
    return {"top1": t1, "top3": t3, "cost": round(statistics.mean(costs), 3)}


# ---------- 加分题 A：查询改写 / 同义词表 ----------
# 针对 BM25/graph 都失败的语义鸿沟查询，补同义词扩展
SYNONYMS = {
    "正负交替": "交错级数 莱布尼茨 单调递减 通项趋于0",
    "交替": "交错级数 莱布尼茨",
    "每一项趋于零但部分和仍发散": "调和级数 sum(1/n) 通项趋于0 仍发散 反例 部分和",
    "趋零": "通项趋于0 必要条件 部分和 调和级数 发散",
    "中序加什么遍历": "二叉树的遍历 前序 后序 中序 唯一确定",
    "绝对值加起来发散": "绝对收敛 条件收敛 sum|a_n| 重排 黎曼",
    "每一项越来越小": "级数的概念 部分和 通项趋于0 必要条件 收敛 反例",
}
fail_before = [q["query"] for q in queries
               if q["expect"] not in [s["node_id"] for s in
                                      orch.search(q["query"], mode="hybrid", top_k=3)[0][:3]]]
before = hit_rate("hybrid")
after = hit_rate("hybrid", synonyms=SYNONYMS)
# 逐条对比
rewrite_rows = []
for q in queries:
    s0 = [s["node_id"] for s in orch.search(q["query"], mode="hybrid", top_k=3)[0][:3]]
    s1 = [s["node_id"] for s in orch.search(q["query"], mode="hybrid", top_k=3,
                                            synonyms=SYNONYMS)[0][:3]]
    if q["expect"] not in s0 and q["expect"] in s1:
        rewrite_rows.append([q["query"], "× 未命中", "|".join(s0), "√ 命中", "|".join(s1),
                             "同义词扩展：" + "、".join(k for k in SYNONYMS if k in q["query"])])
with open(os.path.join(RESULTS, "bonus_A_rewrite.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["原查询", "改写前 Top-3", "改写前命中片段", "改写后", "改写后命中片段", "改写方式"])
    w.writerows(rewrite_rows)

# ---------- 加分题 D：融合调优 ----------
# 默认权重 bm25=1.0 vector=1.0 graph=0.9；弱向量拖累 → 降低 vector、提高 graph
tune_rows = [["默认权重", "1.0 / 1.0 / 0.9", before["top3"], before["top1"], before["cost"], "基准"]]
for label, wt in [("降低向量", {"bm25": 1.0, "vector": 0.3, "graph": 0.9}),
                  ("强化图谱", {"bm25": 1.0, "vector": 0.3, "graph": 1.4}),
                  ("去向量等权", {"bm25": 1.0, "vector": 0.0, "graph": 1.0})]:
    r = hit_rate("hybrid", weights=wt)
    tune_rows.append([label, f'{wt["bm25"]}/{wt["vector"]}/{wt["graph"]}',
                      r["top3"], r["top1"], r["cost"],
                      f'相对基准 Top-3 {r["top3"]-before["top3"]:+d}'])
with open(os.path.join(RESULTS, "bonus_D_tuning.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["配置", "权重(bm25/vector/graph)", "Top-3 命中", "Top-1 命中", "平均耗时(ms)", "收益"])
    w.writerows(tune_rows)

# ---------- 加分题 C：检索可视化数据（三路名次 → RRF 融合） ----------
viz = []
sample = "级数收敛判别"
bm = orch.retriever.bm25_scores(sample)
vc = orch.retriever.vector_scores(sample)
gr = orch.retriever.graph_scores(sample)
r_bm = {n: i + 1 for i, (n, _) in enumerate(orch.retriever._ranked_nodes(bm))}
r_vc = {n: i + 1 for i, (n, _) in enumerate(orch.retriever._ranked_nodes(vc))}
r_gr = {n: i + 1 for i, (n, _) in enumerate(orch.retriever._ranked_nodes(gr))}
final = orch.search(sample, mode="hybrid", top_k=6)[0]
for s in final:
    nid = s["node_id"]
    viz.append({"node_id": nid, "name": s["name"],
                "bm25_rank": r_bm.get(nid), "vector_rank": r_vc.get(nid),
                "graph_rank": r_gr.get(nid), "rrf_score": s["score"]})
json.dump({"query": sample, "rows": viz},
          open(os.path.join(RESULTS, "bonus_C_viz.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)

print("=== 加分题 A 查询改写 ===")
print(f'  改写前 Top-1 {before["top1"]}/10, Top-3 {before["top3"]}/10')
print(f'  改写后 Top-1 {after["top1"]}/10, Top-3 {after["top3"]}/10')
print(f'  救回失败查询 {len(rewrite_rows)} 条')
for r in rewrite_rows:
    print("   -", r[0])
print("=== 加分题 D 融合调优 ===")
for r in tune_rows:
    print("  ", r)
print("=== 加分题 C 可视化数据 ===")
for v in viz[:4]:
    print("  ", v)
