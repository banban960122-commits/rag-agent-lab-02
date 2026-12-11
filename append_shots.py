# -*- coding: utf-8 -*-
"""在报告附录末尾追加 queries.json 全文与 7 张截图（按顺序，每段图注后跟图）。"""
import subprocess, json, os

EDSDK = "/root/.codebuddy/plugins/cache/workbuddy-docx/workbuddy-docx/--WORKBUDDY_BUILD_VERSION-/scripts/wb/local/edsdk.py"
FID = "/workspace/实验二_RAG智能体_实验报告.docx"
ARGS = "/tmp/rag_args2.json"


def call(tool, params):
    params = dict(params); params["file_id"] = FID
    with open(ARGS, "w", encoding="utf-8") as f:
        json.dump(params, f, ensure_ascii=False)
    r = subprocess.run(["python3.11", EDSDK, "call", tool, "--json-file", ARGS],
                       capture_output=True, text=True)
    out = (r.stdout or "") + (r.stderr or "")
    try:
        return json.loads(out.strip().splitlines()[0])
    except Exception:
        print("  解析失败:", out[:200]); return {}


def para(idx, text):
    r = call("doc_insert_paragraph_with_text", {"idx": idx, "text": text})
    return r.get("next_index", idx + len(text) + 1)


def image(idx, path, w, h):
    r = call("doc_insert_image", {"idx": idx, "image_path": path, "w": w, "h": h})
    ni = r.get("last_edit_index", idx + 1)
    # 图片后补一个段落分隔符，避免后续内容与图挤在同一段
    r2 = call("doc_insert_paragraph_with_text", {"idx": ni, "text": ""})
    return r2.get("next_index", ni + 1)


# 当前末尾
r = call("doc_get_last_operable_pos", {})
pos = r["position"]
print("起始末尾位置:", pos)

# queries.json 全文
qtext = open("/workspace/rag-lab/queries.json", encoding="utf-8").read()
pos = para(pos, "queries.json 全文（10 条，含 expect 知识点 id）：")
pos = para(pos, qtext.replace("\n", " ")[:900])

# 7 张截图：图注 + 图
SHOTS = "/workspace/rag-lab/screenshots"
shots = [
    ("图 2-1　五智能体闭环时序图（7 步调用链）", "图2-1_闭环时序图.png", 620, 355),
    ("图 2-2　hybrid 模式检索 sources 与 signals（三路名次 + RRF）", "图2-2_四模式检索_sources_signals.png", 620, 498),
    ("图 2-2b　切换 bm25 模式的检索结果", "图2-2b_bm25模式检索.png", 620, 498),
    ("图 2-2c　后端接口与真实 JSON 返回", "图2-2c_接口与真实返回.png", 620, 400),
    ("图 2-3　新增课程「数据结构」下拉与检索命中 ds_bst", "图2-3_新课程下拉与检索命中.png", 620, 498),
    ("图 2-4　RRF 融合前后名次可视化（加分题 C）", "图2-4_RRF融合可视化.png", 620, 310),
    ("图 2-4b　加分题 A/B/D 改造前后量化对比", "图2-4b_加分题效果对比.png", 620, 355),
]
for caption, fn, w, h in shots:
    pos = para(pos, caption)
    pos = image(pos, os.path.join(SHOTS, fn), w, h)
    print("已插入:", fn)

# 保存
r = call("save_file", {"file_path": FID})
print("保存:", r)
