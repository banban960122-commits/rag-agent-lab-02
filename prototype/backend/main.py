# -*- coding: utf-8 -*-
"""实验二 RAG 智能体原型 · FastAPI 后端。启动：uvicorn main:app --reload --port 8000"""
import time
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from orchestrator import Orchestrator
from agents import run_loop

app = FastAPI(title="RAG 智能体实验二", description="BM25 / 向量 / GraphRAG 三路召回 + RRF 融合", version="2.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

orch = Orchestrator()


class SearchReq(BaseModel):
    query: str
    mode: str = "hybrid"      # bm25 | vector | graph | hybrid | no_graph | no_vector
    top_k: int = 3


@app.get("/api/rag/stats")
def rag_stats():
    return orch.stats()


@app.get("/api/subjects")
def subjects():
    return {"subjects": orch.subjects()}


@app.post("/api/search")
def search(req: SearchReq):
    t0 = time.perf_counter()
    sources, signals = orch.search(req.query, mode=req.mode, top_k=req.top_k)
    cost = (time.perf_counter() - t0) * 1000
    return {"query": req.query, "mode": req.mode, "top_k": req.top_k,
            "sources": sources, "signals": signals, "cost_ms": round(cost, 3)}


@app.get("/api/kg/{uid}")
def kg(uid: str):
    return orch.kg(uid)


@app.get("/api/path/{uid}")
def path(uid: str):
    return orch.path(uid)


@app.get("/api/agent/loop")
def agent_loop(query: str = "级数收敛判别"):
    return run_loop(orch, query)


@app.get("/")
def root():
    return {"service": "RAG 智能体实验二", "docs": "/docs", "stats": "/api/rag/stats"}
