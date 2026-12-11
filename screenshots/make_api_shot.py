# -*- coding: utf-8 -*-
"""图 2-2c：API 接口与真实 JSON 返回；图 2-4b：加分题效果对比。"""
import os, json, csv, requests
from playwright.sync_api import sync_playwright

OUT = "/workspace/rag-lab/screenshots"
API = "http://127.0.0.1:8000"

# 取真实接口返回
stats = requests.get(API + "/api/rag/stats", timeout=5).json()
resp = requests.post(API + "/api/search", json={"query": "级数收敛判别", "mode": "hybrid", "top_k": 3}, timeout=5).json()
kg = requests.get(API + "/api/kg/u_1001", timeout=5).json()
path = requests.get(API + "/api/path/u_1001", timeout=5).json()

def pretty(o):
    return json.dumps(o, ensure_ascii=False, indent=2)

def esc(s):
    import html
    return html.escape(s)

API_HTML = f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:"Noto Sans CJK SC",sans-serif;background:#eef2f8;padding:22px}}
h1{{font-size:17px;color:#1e3a5f;margin-bottom:3px}}
.sub{{font-size:12px;color:#64748b;margin-bottom:14px}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:12px}}
.panel{{background:#fff;border:1px solid #d9e2ef;border-radius:9px;overflow:hidden}}
.t{{background:#f1f5fb;padding:8px 13px;font-size:12px;font-weight:700;color:#334155;border-bottom:1px solid #d9e2ef}}
.t .m{{color:#059669;font-size:11px;margin-left:6px}}
pre{{background:#0f172a;color:#a5f3fc;padding:11px;font-size:10.5px;line-height:1.5;overflow:auto;max-height:300px;margin:0}}
.full{{grid-column:1/3}}
</style></head><body>
<h1>图 2-2c　后端接口与真实返回（FastAPI · /docs）</h1>
<div class="sub">GET /api/rag/stats ｜ POST /api/search ｜ GET /api/kg/u_1001 ｜ GET /api/path/u_1001 —— 均为本地服务真实响应</div>
<div class="grid">
 <div class="panel"><div class="t">GET /api/rag/stats<span class="m">200 OK</span></div><pre>{esc(pretty(stats))}</pre></div>
 <div class="panel"><div class="t">POST /api/search　{{"query":"级数收敛判别","mode":"hybrid","top_k":3}}<span class="m">200 OK</span></div><pre>{esc(pretty(resp))}</pre></div>
 <div class="panel full"><div class="t">GET /api/path/u_1001（学习路径，拓扑排序）<span class="m">200 OK</span></div><pre>{esc(pretty(path))}</pre></div>
</div></body></html>"""

with open("/tmp/api.html", "w", encoding="utf-8") as f:
    f.write(API_HTML)

# 加分题对比图：读取真实 CSV
def read_csv(p):
    with open(p, encoding="utf-8-sig") as f:
        return list(csv.reader(f))

rw = read_csv("/workspace/rag-lab/results/bonus_A_rewrite.csv")
tn = read_csv("/workspace/rag-lab/results/bonus_D_tuning.csv")

def table(rows):
    h = "<tr>" + "".join(f"<th>{esc(x)}</th>" for x in rows[0]) + "</tr>"
    b = "".join("<tr>" + "".join(f"<td>{esc(x)}</td>" for x in r) + "</tr>" for r in rows[1:])
    return f"<table>{h}{b}</table>"

BONUS_HTML = f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:"Noto Sans CJK SC",sans-serif;background:#fff;padding:24px 28px}}
h1{{font-size:17px;color:#1e3a5f;margin-bottom:3px}}
.sub{{font-size:12px;color:#64748b;margin-bottom:16px}}
h2{{font-size:13.5px;color:#334155;margin:16px 0 7px}}
table{{border-collapse:collapse;width:100%;font-size:11.5px;margin-bottom:6px}}
th{{background:#1e3a5f;color:#fff;padding:7px 8px;text-align:left}}
td{{border:1px solid #d9e2ef;padding:6px 8px;color:#334155}}
tr:nth-child(even) td{{background:#f8fafc}}
.kpi{{display:flex;gap:12px;margin-bottom:8px}}
.k{{background:#ecfdf5;border:1px solid #a7f3d0;border-radius:8px;padding:9px 14px;flex:1}}
.k b{{display:block;font-size:19px;color:#047857}}
.k span{{font-size:11px;color:#64748b}}
</style></head><body>
<h1>图 2-4b　加分题效果：改造前后量化对比</h1>
<div class="sub">数据来自 bonus.py 对本地检索服务的真实评测运行（10 条查询 × hybrid）</div>
<div class="kpi">
 <div class="k"><b>8/10 → 10/10</b><span>加分题 A：Top-3 命中（同义词改写）</span></div>
 <div class="k"><b>6/10 → 8/10</b><span>加分题 A：Top-1 命中</span></div>
 <div class="k"><b>2 条 → 0 条</b><span>语义鸿沟失败查询被救回</span></div>
</div>
<h2>加分题 A · 查询改写 / 同义词表（救回 2 条失败查询）</h2>
{table(rw)}
<h2>加分题 D · 融合权重调优（bm25 / vector / graph）</h2>
{table(tn)}
<h2>加分题 B · 评测自动化</h2>
<table><tr><th>脚本</th><th>覆盖范围</th><th>输出</th></tr>
<tr><td>eval_run.py</td><td>10 条查询 × 6 种配置 × 5 次重复</td><td>table2-1.csv / table2-2.csv / eval_detail.csv / summary.json</td></tr></table>
</body></html>"""

with open("/tmp/bonus.html", "w", encoding="utf-8") as f:
    f.write(BONUS_HTML)

with sync_playwright() as p:
    b = p.chromium.launch(headless=True, executable_path="/usr/bin/chromium",
                          args=["--no-sandbox", "--disable-dev-shm-usage"])
    for html, name, w, h in [("/tmp/api.html", "图2-2c_接口与真实返回.png", 1120, 720),
                             ("/tmp/bonus.html", "图2-4b_加分题效果对比.png", 1120, 640)]:
        pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=2)
        pg.goto("file://" + html); pg.wait_for_timeout(300)
        pg.screenshot(path=os.path.join(OUT, name), full_page=True)
        print("已生成:", name)
        pg.close()
    b.close()
