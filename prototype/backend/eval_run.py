# -*- coding: utf-8 -*-
"""评测自动化（加分题 B）：一键跑 N 条查询 × 6 种配置，输出 CSV 与 JSON 明细。
用法：python3.11 eval_run.py
"""
import json, csv, time, os, statistics
from orchestrator import Orchestrator

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "..", "..", "results")
os.makedirs(RESULTS, exist_ok=True)

MODES = ["bm25", "vector", "graph", "hybrid", "no_graph", "no_vector"]
REPEAT = 5  # 每条查询重复 5 次取平均耗时，降低抖动


def main():
    orch = Orchestrator()
    queries = json.load(open(os.path.join(HERE, "queries.json"), encoding="utf-8"))

    detail = []       # 逐条明细
    summary = {}      # 每模式汇总
    costs = {m: [] for m in MODES}

    for m in MODES:
        top1 = top3 = 0
        for q in queries:
            t0 = time.perf_counter()
            for _ in range(REPEAT):
                sources, signals = orch.search(q["query"], mode=m, top_k=3)
            cost = (time.perf_counter() - t0) * 1000 / REPEAT
            costs[m].append(cost)
            got1 = [s["node_id"] for s in sources[:1]]
            got3 = [s["node_id"] for s in sources[:3]]
            h1 = q["expect"] in got1
            h3 = q["expect"] in got3
            top1 += int(h1)
            top3 += int(h3)
            detail.append({"mode": m, "query": q["query"], "expect": q["expect"],
                           "top1": got1[0] if got1 else "", "top3": "|".join(got3),
                           "hit1": "√" if h1 else "×", "hit3": "√" if h3 else "×",
                           "cost_ms": round(cost, 3), "signals": json.dumps(signals, ensure_ascii=False)})
        summary[m] = {"top1": top1, "top3": top3, "n": len(queries),
                      "avg_cost_ms": round(statistics.mean(costs[m]), 3)}

    # 表 2-1 CSV（四模式）
    with open(os.path.join(RESULTS, "table2-1.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["模式", "Top-1 命中", "Top-3 命中", "平均耗时(ms)", "典型失败查询"])
        for m in ["bm25", "vector", "graph", "hybrid"]:
            fails = [d["query"] for d in detail if d["mode"] == m and d["hit3"] == "×"]
            w.writerow([m, f'{summary[m]["top1"]}/10', f'{summary[m]["top3"]}/10',
                        summary[m]["avg_cost_ms"], "；".join(fails[:2]) or "—"])

    # 表 2-2 CSV（消融）
    hyb = summary["hybrid"]["top3"]
    with open(os.path.join(RESULTS, "table2-2.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["配置", "Top-3 命中", "相对 hybrid", "平均耗时(ms)", "说明"])
        for m, label in [("hybrid", "hybrid"), ("no_graph", "去 GraphRAG"), ("no_vector", "去向量")]:
            delta = summary[m]["top3"] - hyb
            w.writerow([label, f'{summary[m]["top3"]}/10', "—" if m == "hybrid" else f"{delta:+d}",
                        summary[m]["avg_cost_ms"],
                        "原始三路融合" if m == "hybrid" else ("仅 BM25+向量" if m == "no_graph" else "仅 BM25+GraphRAG")])

    # 逐条明细 CSV
    with open(os.path.join(RESULTS, "eval_detail.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["mode", "query", "expect", "top1", "top3", "hit1", "hit3", "cost_ms", "signals"])
        w.writeheader()
        w.writerows(detail)

    # 汇总 JSON
    json.dump({"summary": summary, "stats": orch.stats(),
               "queries": len(queries), "repeat": REPEAT},
              open(os.path.join(RESULTS, "summary.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)

    print("=== 表 2-1 四模式 ===")
    for m in ["bm25", "vector", "graph", "hybrid"]:
        print(f'  {m:8s} Top-1 {summary[m]["top1"]}/{len(queries)}  Top-3 {summary[m]["top3"]}/{len(queries)}  '
              f'{summary[m]["avg_cost_ms"]:.3f} ms')
    print("=== 表 2-2 消融 ===")
    for m in ["hybrid", "no_graph", "no_vector"]:
        print(f'  {m:10s} Top-3 {summary[m]["top3"]}/{len(queries)}  ({summary[m]["top3"]-hyb:+d})  '
              f'{summary[m]["avg_cost_ms"]:.3f} ms')
    print("结果已写入 results/ 目录")


if __name__ == "__main__":
    main()
