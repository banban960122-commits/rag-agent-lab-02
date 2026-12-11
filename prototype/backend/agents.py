# -*- coding: utf-8 -*-
"""五大智能体与六步闭环：Planner → Curator → Tutor → Tester → Analyst → 报告。"""


def run_loop(orch, query, learner="u_1001"):
    """返回六步闭环的时序记录（用于时序图与 /api/agent/loop）。"""
    steps = []

    # ① 规划 Planner
    plan = {"goal": query, "learner": learner,
            "target": "根据学习者画像与图谱确定下一步讲解知识点"}
    steps.append({"agent": "Planner", "action": "规划学习任务", "detail": plan})

    # ② 检索 Curator（混合检索）
    sources, signals = orch.search(query, mode="hybrid", top_k=3)
    steps.append({"agent": "Curator", "action": "混合检索三路召回 + RRF 融合",
                  "detail": {"sources": [s["node_id"] for s in sources], "signals": signals}})

    # ③ 讲解 Tutor（引用检索片段）
    top = sources[0] if sources else None
    steps.append({"agent": "Tutor", "action": "生成讲解并附「参考」引用",
                  "detail": {"node": top["node_id"] if top else None,
                             "citation": top["snippet"] if top else "无检索结果"}})

    # ④ 测评 Tester（出一道题）
    node = None
    for g in orch.graphs.values():
        for n in g["nodes"]:
            if top and n["id"] == top["node_id"]:
                node = n
    quiz = node["items"][0]["q"] if node else "（无可用题目）"
    steps.append({"agent": "Tester", "action": "依据知识点出题测评", "detail": {"quiz": quiz}})

    # ⑤ 更新数字孪生 Analyst
    steps.append({"agent": "Analyst", "action": "更新学习者画像（掌握度）",
                  "detail": {"user": learner, "mastery_delta": +0.05 if top else 0.0}})

    # ⑥ 报告
    steps.append({"agent": "Orchestrator", "action": "汇总生成学习报告",
                  "detail": {"steps": len(steps) + 1, "top_node": top["node_id"] if top else None}})
    return {"query": query, "steps": steps, "report": {
        "planner": plan["target"], "cited_node": top["node_id"] if top else None,
        "quiz": quiz, "sources": [s["node_id"] for s in sources]}}
