> **在线仓库**：https://github.com/banban960122-commits/rag-agent-lab-02

# 实验二 · RAG 智能体：混合检索与消融（提交物）

《数字媒体程序设计》实验二完整提交物：一套**真实可运行**的 RAG 检索原型 + 评测数据 + 实验报告 + 界面截图。

## 快速开始
```bash
cd prototype/backend
pip install fastapi uvicorn requests
python3.11 data/gen_kg.py                # 生成 5 门课程图谱（可选，已随附）
python3.11 uvicorn main:app --reload --port 8000
# 另开终端
cd prototype/frontend-react && python3.11 -m http.server 8080
```
- Swagger 文档：http://127.0.0.1:8000/docs
- 检索控制台：http://127.0.0.1:8080/index.html

## 复现评测数据
```bash
cd prototype/backend
python3.11 eval_run.py     # 表 2-1 / 2-2 + 逐条明细 + summary.json
python3.11 bonus.py        # 加分题 A / C / D 量化对比数据
```

## 目录说明
| 路径 | 内容 |
|---|---|
| `prototype/backend/retriever.py` | BM25（中文二元组 + 标题加权）、离线哈希 TF-IDF 向量、GraphRAG 1 跳扩展、RRF 融合 |
| `prototype/backend/orchestrator.py` | 语料构建 + 五门课程登记（含新增 `mycourse`） |
| `prototype/backend/agents.py` | Planner / Curator / Tutor / Tester / Analyst 六步闭环 |
| `prototype/backend/main.py` | FastAPI：/api/rag/stats、/api/search、/api/kg、/api/path、/api/agent/loop |
| `prototype/backend/data/kg_*.json` | 4 门基础课程 + 新增课程图谱（6 个知识点、6 道题） |
| `prototype/frontend-react/` | 学科下拉（第 4 处登记）与检索控制台 |
| `queries.json` | 10 条评测集（含期望知识点 id） |
| `results/` | 表 2-1、2-2、逐条明细 CSV、加分题对比 CSV、可视化数据 |
| `screenshots/` | 图 2-1 ~ 2-4 全部截图及生成脚本 |

## 关键结论（真实运行数据）
| 模式 | Top-1 | Top-3 | 平均耗时 |
|---|---|---|---|
| bm25 | 6/10 | 8/10 | 0.150 ms |
| vector | 6/10 | 10/10 | 3.729 ms |
| graph | 3/10 | 8/10 | 0.199 ms |
| hybrid | 6/10 | 8/10 | 4.045 ms |

- **消融**：去掉向量路后耗时从 4.045 ms 降到 0.312 ms（约 13 倍），Top-3 命中不变，说明离线哈希向量在本语料上性价比低。
- **加分题 A**：同义词改写救回 2 条语义鸿沟失败查询，Top-3 命中 8/10 → 10/10。
- **加分题 B/C/D**：评测自动化脚本、RRF 名次可视化、融合权重调优数据齐全。

> 新增课程四处改动：① `data/kg_mycourse.json` ② `orchestrator.py` 的 `GRAPH_FILES` ③ `api.js` 的 `SUBJECTS` ④ 前端下拉（由 `/api/subjects` 动态加载）。重启后端后语料自动重建（132 块）。
