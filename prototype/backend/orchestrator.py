# -*- coding: utf-8 -*-
"""编排器：加载四门课程图谱 + 新增课程，构建语料与检索器，并提供六步闭环。"""
import json, os
from retriever import Retriever, build_corpus

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

# 四门基础课程 + 一门新增课程（实验步骤 4：在此登记）
GRAPH_FILES = {
    "math": "kg_math.json",
    "code": "kg_code.json",
    "linalg": "kg_linalg.json",
    "calculus": "kg_calculus.json",
    "mycourse": "kg_mycourse.json",   # ← 新增课程登记（第 3 处改动）
}


def load_kg(fname):
    with open(os.path.join(DATA, fname), "r", encoding="utf-8") as f:
        return json.load(f)


class Orchestrator:
    def __init__(self):
        self.graphs = {k: load_kg(v) for k, v in GRAPH_FILES.items()}
        self.corpus = build_corpus(self.graphs)
        self.retriever = Retriever(self.corpus, graphs=self.graphs)
        self.last_error = ""

    def stats(self):
        by_subject = {}
        for d in self.corpus:
            by_subject[d["subject"]] = by_subject.get(d["subject"], 0) + 1
        return {"total_chunks": len(self.corpus), "nodes": sum(len(g["nodes"]) for g in self.graphs.values()),
                "by_subject": by_subject, "subjects": list(self.graphs.keys()),
                "vector_dim": 2048, "rrf_k": 60}

    def subjects(self):
        return [{"id": k, "name": v["subject"], "chapter": v["chapter"],
                 "nodes": len(v["nodes"])} for k, v in self.graphs.items()]

    def kg(self, uid="u_1001"):
        return {"user": uid, "graphs": [
            {"subject": v["subject"],
             "nodes": [{"id": n["id"], "name": n["name"], "requires": n["requires"]} for n in v["nodes"]]}
            for v in self.graphs.values()]}

    def path(self, uid="u_1001"):
        # 学习路径：按 requires 拓扑排序（先基础后进阶）
        nodes = {}
        for g in self.graphs.values():
            for n in g["nodes"]:
                nodes[n["id"]] = n
        visited, order = set(), []

        def visit(nid):
            if nid in visited or nid not in nodes:
                return
            visited.add(nid)
            for r in nodes[nid]["requires"]:
                visit(r)
            order.append(nid)

        for nid in nodes:
            visit(nid)
        return {"user": uid, "path": order, "count": len(order)}

    def search(self, query, mode="hybrid", top_k=3, weights=None, synonyms=None):
        return self.retriever.search(query, mode=mode, top_k=top_k,
                                     weights=weights, synonyms=synonyms)
