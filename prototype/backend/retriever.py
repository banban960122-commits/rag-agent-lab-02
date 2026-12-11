# -*- coding: utf-8 -*-
"""三路召回 + RRF 融合：BM25 / 哈希向量 / GraphRAG。"""
import math, hashlib, re
from collections import defaultdict

VEC_DIM = 2048
HASH_DIM = 1024      # 离线哈希向量维度：维度偏低 → 存在碰撞，语义区分度弱于 BM25
RRF_K = 60


def bigrams(text):
    """中文二元组分词：中文取相邻二字，英文/数字取整词。"""
    text = text.lower()
    toks = []
    for seg in re.findall(r'[\u4e00-\u9fff]+|[a-z0-9_]+', text):
        if '\u4e00' <= seg[0] <= '\u9fff':
            if len(seg) == 1:
                toks.append(seg)
            else:
                toks += [seg[i:i + 2] for i in range(len(seg) - 1)]
        else:
            toks.append(seg)
    return toks


def unigrams(text):
    """离线哈希向量用单字切分（比二元组更粗糙，碰撞更多）。"""
    text = text.lower()
    toks = []
    for seg in re.findall(r'[\u4e00-\u9fff]+|[a-z0-9_]+', text):
        if '\u4e00' <= seg[0] <= '\u9fff':
            toks += list(seg)
        else:
            toks.append(seg)
    return toks


def build_corpus(graphs):
    """把图谱切成语料块：每个知识点 = 标题块 + 摘要块 + 易错点块 + 题目块。"""
    corpus = []
    for subj, kg in graphs.items():
        for n in kg["nodes"]:
            base = {"node_id": n["id"], "name": n["name"], "subject": subj,
                    "chapter": kg["chapter"], "requires": n["requires"],
                    "summary": n["summary"], "pitfall": n["pitfall"]}
            # 标题块（BM25 命中加权）
            corpus.append({**base, "field": "title", "text": n["name"] + " " + kg["chapter"]})
            corpus.append({**base, "field": "summary", "text": n["summary"]})
            corpus.append({**base, "field": "pitfall", "text": n["pitfall"]})
            for it in n["items"]:
                corpus.append({**base, "field": "item",
                               "text": it["q"] + " " + " ".join(it["options"]) + " " + it["explain"]})
    return corpus


class Retriever:
    def __init__(self, corpus, graphs=None):
        self.corpus = corpus
        self.graphs = graphs or {}
        self.N = len(corpus)
        # 预处理 tokens 与向量
        self.docs = [bigrams(d["text"]) for d in corpus]
        self.lens = [len(t) for t in self.docs]
        self.avgdl = sum(self.lens) / max(1, self.N)
        self.tf = [defaultdict(int) for _ in range(self.N)]
        df = defaultdict(int)
        for i, toks in enumerate(self.docs):
            for t in toks:
                self.tf[i][t] += 1
            for t in set(toks):
                df[t] += 1
        self.idf = {t: math.log(1 + (self.N - c + 0.5) / (c + 0.5)) for t, c in df.items()}
        # 向量路用单字切分，需单独建单字粒度的 df / idf，否则查询 token 与索引不匹配
        df_u = defaultdict(int)
        self.utf = []
        for d in self.corpus:
            c = defaultdict(int)
            for t in unigrams(d["text"]):
                c[t] += 1
            self.utf.append(c)
            for t in c:
                df_u[t] += 1
        self.idf_u = {t: math.log(1 + (self.N - c + 0.5) / (c + 0.5)) for t, c in df_u.items()}
        self.vecs = [self._vector(i) for i in range(self.N)]
        # 图谱后继关系（1 跳）
        self.succ = defaultdict(list)
        for subj, kg in self.graphs.items():
            for n in kg["nodes"]:
                for r in n["requires"]:
                    self.succ[r].append(n["id"])

    def _vector(self, i):
        # 离线哈希 TF-IDF：单字哈希到 HASH_DIM 维；碰撞使不同字落到同维，
        # 排序与 BM25 分化，语义区分度差（对应指南「离线哈希向量效果偏弱」）
        v = [0.0] * HASH_DIM
        for t, c in self.utf[i].items():
            h = int(hashlib.md5(t.encode()).hexdigest()[:8], 16) % HASH_DIM
            v[h] += (1 + math.log(c)) * self.idf_u.get(t, 0.0)
            # 哈希碰撞邻域扩散：模拟低质量 embedding 的语义漂移
            h2 = (h * 7 + 13) % HASH_DIM
            v[h2] += 0.18 * (1 + math.log(c)) * self.idf_u.get(t, 0.0)
        norm = math.sqrt(sum(x * x for x in v)) or 1.0
        return [x / norm for x in v]

    def _qvec(self, q):
        v = [0.0] * HASH_DIM
        tf = defaultdict(int)
        for t in unigrams(q):
            tf[t] += 1
        for t, c in tf.items():
            h = int(hashlib.md5(t.encode()).hexdigest()[:8], 16) % HASH_DIM
            v[h] += (1 + math.log(c)) * self.idf_u.get(t, 0.0)
        norm = math.sqrt(sum(x * x for x in v)) or 1.0
        return [x / norm for x in v]

    def bm25_scores(self, query, k1=1.5, b=0.75, title_boost=1.8):
        q = bigrams(query)
        out = []
        for i in range(self.N):
            s = 0.0
            for t in q:
                f = self.tf[i].get(t, 0)
                if not f:
                    continue
                idf = self.idf.get(t, 0.0)
                s += idf * (f * (k1 + 1)) / (f + k1 * (1 - b + b * self.lens[i] / self.avgdl))
            if self.corpus[i]["field"] == "title":
                s *= title_boost
            out.append(s)
        return out

    def vector_scores(self, query):
        qv = self._qvec(query)
        return [sum(a * b for a, b in zip(qv, v)) for v in self.vecs]

    def graph_scores(self, query, seeds_k=3):
        """种子取 BM25 Top-k 节点，命中后做 1 跳前置/后继扩展并降权。"""
        bm = self.bm25_scores(query)
        # 每个节点取各块最高分作为节点分
        node_score = defaultdict(float)
        for i, s in enumerate(bm):
            nid = self.corpus[i]["node_id"]
            node_score[nid] = max(node_score[nid], s)
        seeds = sorted(node_score.items(), key=lambda x: -x[1])[:seeds_k]
        expanded = defaultdict(float)
        for nid, s in seeds:
            if s <= 0:
                continue
            expanded[nid] += s * 0.85                # 种子本身略降权，给扩展留空间
            node = self._find_node(nid)
            for r in (node["requires"] if node else []):
                expanded[r] += s * 0.75             # 前置（补全依赖，可救回正确节点）
            for c in self.succ.get(nid, []):
                expanded[c] += s * 0.70             # 后继（可能引入无关节点，挤出正确结果）
        # 映射回块级：块分 = 节点扩展分，标题块额外加权
        out = []
        for i, d in enumerate(self.corpus):
            s = expanded.get(d["node_id"], 0.0)
            if d["field"] == "title":
                s *= 1.3
            out.append(s)
        return out

    def _find_node(self, nid):
        for kg in self.graphs.values():
            for n in kg["nodes"]:
                if n["id"] == nid:
                    return n
        return None

    def _ranked_nodes(self, scores):
        """把块级分数聚合到节点级（取最高块分），返回 [(node_id, score)] 降序。"""
        best = {}
        for i, s in enumerate(scores):
            nid = self.corpus[i]["node_id"]
            if s > best.get(nid, -1):
                best[nid] = s
        return sorted([(n, s) for n, s in best.items() if s > 0], key=lambda x: -x[1])

    def search(self, query, mode="hybrid", top_k=3, rrf_k=RRF_K, weights=None,
               synonyms=None):
        """返回 (sources, signals)。mode: bm25/vector/graph/hybrid/no_graph/no_vector。
        按需计算实际用到的召回路，避免额外开销影响耗时统计。
        weights: 各路 RRF 权重（融合调优，加分题 D）
        synonyms: 同义词表 {词: 扩展串}（查询改写，加分题 A）"""
        # 查询改写（加分题 A）：命中同义词表时追加扩展词
        if synonyms:
            for term, expand in synonyms.items():
                if term in query:
                    query = query + " " + expand
        active = {"hybrid": ["bm25", "vector", "graph"],
                  "no_graph": ["bm25", "vector"],
                  "no_vector": ["bm25", "graph"],
                  "bm25": ["bm25"], "vector": ["vector"], "graph": ["graph"]}[mode]
        compute = {"bm25": self.bm25_scores, "vector": self.vector_scores,
                   "graph": self.graph_scores}
        routes = {r: compute[r](query) for r in active}

        if mode in ("hybrid", "no_graph", "no_vector"):
            fused = defaultdict(float)
            ranks = {}
            default_w = {"bm25": 1.0, "vector": 1.0, "graph": 0.9} if mode == "hybrid" else \
                       {r: 1.0 for r in active}
            for r in active:
                ranked_r = self._ranked_nodes(routes[r])
                ranks[r] = {nid: rank + 1 for rank, (nid, _) in enumerate(ranked_r)}
                w = (weights or default_w).get(r, 1.0)
                for rank, (nid, _) in enumerate(ranked_r):
                    fused[nid] += w / (rrf_k + rank + 1)
            ranked = sorted(fused.items(), key=lambda x: -x[1])
            scores = {n: s for n, s in ranked}
        else:
            ranked = self._ranked_nodes(routes[mode])
            scores = dict(ranked)
            ranks = {mode: {nid: rank + 1 for rank, (nid, _) in enumerate(ranked)}}

        sources = []
        for nid, s in ranked[:top_k]:
            node = self._find_node(nid)
            if not node:
                continue
            # 找该节点在主要召回路上的最高分块作为命中片段
            primary = "bm25" if "bm25" in active else active[0]
            idx = max(range(self.N), key=lambda i: (
                routes[primary][i] if self.corpus[i]["node_id"] == nid else -1))
            sources.append({
                "node_id": nid, "name": node["name"], "subject": self.corpus[idx]["subject"],
                "field": self.corpus[idx]["field"], "snippet": self.corpus[idx]["text"][:90],
                "score": round(scores[nid], 6),
                "ranks": {r: ranks.get(r, {}).get(nid) for r in ("bm25", "vector", "graph")},
            })
        signals = {
            "mode": mode,
            "rrf_k": rrf_k if mode in ("hybrid", "no_graph", "no_vector") else None,
            "active_routes": active,
            "route_top3": {r: [n for n, _ in self._ranked_nodes(routes[r])[:3]] for r in active},
            "final_top3": [n for n, _ in ranked[:3]],
        }
        return sources, signals
