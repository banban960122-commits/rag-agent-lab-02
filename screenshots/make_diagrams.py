# -*- coding: utf-8 -*-
"""生成 图2-1 闭环时序图、图2-4 RRF 可视化与加分题对比图（HTML 渲染 → 截图）。"""
import os, json
from playwright.sync_api import sync_playwright

OUT = "/workspace/rag-lab/screenshots"
RESULTS = "/workspace/rag-lab/results"

# ---------- 图 2-1 闭环时序图（用 HTML/SVG 绘制，离线可用） ----------
SEQ_HTML = """<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:"Noto Sans CJK SC",sans-serif;background:#fff;padding:26px 30px}
h1{font-size:17px;color:#1e3a5f;margin-bottom:4px}
.sub{font-size:12px;color:#64748b;margin-bottom:20px}
.actors{display:flex;justify-content:space-between;margin-bottom:8px;padding:0 10px}
.actor{background:#1e3a5f;color:#fff;border-radius:7px;padding:8px 6px;font-size:11.5px;font-weight:700;text-align:center;min-width:88px}
.actor.o{background:#2563eb}.actor.c{background:#0891b2}.actor.t{background:#7c3aed}
.actor.s{background:#059669}.actor.a{background:#d97706}
.lines{position:relative;height:430px}
.lifeline{position:absolute;top:0;bottom:0;width:1px;border-left:1px dashed #cbd5e1}
.step{position:absolute;left:20px;right:20px;display:flex;align-items:center;font-size:12px}
.step .no{background:#e0e7ff;color:#3730a3;border-radius:50%;width:22px;height:22px;display:inline-flex;align-items:center;justify-content:center;font-weight:700;font-size:11px;margin-right:8px;flex-shrink:0}
.step .arrow{flex:1;color:#334155;border-bottom:1px solid #94a3b8;position:relative;padding-bottom:3px}
.step .arrow b{color:#1e40af}
.step .lbl{background:#f1f5f9;border:1px solid #d9e2ef;border-radius:5px;padding:3px 9px;font-size:11.5px;margin-left:8px;white-space:nowrap}
.foot{margin-top:16px;font-size:11.5px;color:#64748b;line-height:1.7}
.badge{display:inline-block;background:#dcfce7;color:#166534;border-radius:4px;padding:1px 7px;font-size:11px;margin-right:4px}
</style></head><body>
<h1>图 2-1　五智能体学习闭环时序图</h1>
<div class="sub">Planner → Curator → Tutor → Tester → Analyst → 报告，共 6 步；检索发生于 Curator，引用回传 Tutor</div>
<div class="actors">
  <div class="actor">学习者 U</div><div class="actor o">Orchestrator</div>
  <div class="actor">Planner</div><div class="actor c">Curator</div>
  <div class="actor t">Tutor</div><div class="actor s">Tester</div><div class="actor a">Analyst</div>
</div>
<div class="lines" id="lines"></div>
<div class="foot">
<span class="badge">6 步闭环</span>
① Planner 规划 → ② Curator 三路召回+RRF → ③ Tutor 附「参考」讲解 → ④ Tester 出题 → ⑤ Analyst 更新数字孪生 → ⑥ 生成报告<br>
<span class="badge">可观测</span>每步写入日志与 last_error；Curator 的 sources/signals 可用于审计引用是否支撑回答。
</div>
<script>
const acts=[0,1,2,3,4,5,6];
const steps=[
 ["U→O","① 开始学习：提交问题与目标知识点"],
 ["O→P","② Planner 规划：读取学习者画像 + 图谱"],
 ["P→C","③ Curator 检索：bm25 / vector / graph → RRF 融合"],
 ["C→T","④ 回传 sources 片段，Tutor 生成讲解 + 「参考」引用"],
 ["T→S","⑤ Tutor 讲解完成，Tester 依知识点出测评题"],
 ["S→A","⑥ Tester 判分，Analyst 更新数字孪生掌握度"],
 ["A→O","⑦ Analyst 回写画像，Orchestrator 汇总学习报告"],
];
const box=document.getElementById('lines');
acts.forEach((_,i)=>{const d=document.createElement('div');d.className='lifeline';d.style.left=(7+i*15.5)+'%';box.appendChild(d)});
steps.forEach((s,i)=>{const e=document.createElement('div');e.className='step';e.style.top=(8+i*58)+'px';
 e.innerHTML='<span class="no">'+(i+1)+'</span><span class="arrow"><b>'+s[0]+'</b></span><span class="lbl">'+s[1]+'</span>';
 box.appendChild(e)});
</script></body></html>"""

with open("/tmp/seq.html", "w", encoding="utf-8") as f:
    f.write(SEQ_HTML)

# ---------- 图 2-4 RRF 融合可视化 ----------
viz = json.load(open(os.path.join(RESULTS, "bonus_C_viz.json"), encoding="utf-8"))
rows_html = ""
for v in viz["rows"]:
    def cell(x):
        return f'<td>{x if x is not None else "—"}</td>'
    rows_html += f'<tr><td style="text-align:left"><b>{v["name"]}</b><br><span class="nid">{v["node_id"]}</span></td>' \
                 + cell(v["bm25_rank"]) + cell(v["vector_rank"]) + cell(v["graph_rank"]) \
                 + f'<td class="rrf">{v["rrf_score"]:.6f}</td></tr>'

VIZ_HTML = f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:"Noto Sans CJK SC",sans-serif;background:#fff;padding:26px 30px}}
h1{{font-size:17px;color:#1e3a5f;margin-bottom:4px}}
.sub{{font-size:12px;color:#64748b;margin-bottom:16px}}
.box{{background:#f8fafc;border:1px solid #d9e2ef;border-radius:9px;padding:12px 16px;margin-bottom:16px;font-size:12.5px;line-height:1.8}}
.box code{{background:#e0e7ff;color:#3730a3;padding:1px 6px;border-radius:4px}}
table{{border-collapse:collapse;width:100%;font-size:12px}}
th{{background:#1e3a5f;color:#fff;padding:9px 8px;text-align:center}}
td{{border:1px solid #d9e2ef;padding:8px;text-align:center;color:#334155}}
td.rrf{{background:#ecfdf5;color:#047857;font-weight:700}}
.nid{{color:#94a3b8;font-size:10.5px}}
.legend{{margin-top:14px;font-size:11.5px;color:#64748b}}
</style></head><body>
<h1>图 2-4　三路召回名次与 RRF 融合前后变化（加分题 C）</h1>
<div class="sub">示例查询：「{viz['query']}」　·　RRF 公式 score = Σ w / (k + rank)，k = 60，w = 1.0 / 1.0 / 0.9</div>
<div class="box">
<b>为什么要融合：</b>三路分数量纲不可比（BM25 为稀疏词频得分、向量为余弦相似度、图谱为扩展传播分），<b>直接相加</b>会被量纲大的一路主导；<br>
改用 <code>1/(k+rank)</code> 只依赖<b>名次</b>，天然消除量纲差异，且 k=60 压低头部名次的绝对优势，让多路共同认可的节点上浮。<br>
下表可见：向量路把 ratio_test 排到第 6，而 BM25/GraphRAG 均排第 2，RRF 融合后其总分仍进入 Top-3，体现了「多路共识」。
</div>
<table><tr><th style="text-align:left">知识点</th><th>BM25 名次</th><th>向量名次</th><th>GraphRAG 名次</th><th>RRF 融合得分</th></tr>
{rows_html}
</table>
<div class="legend">名次为空（—）表示该路未把该节点排进有效召回结果；RRF 得分越高排名越前。</div>
</body></html>"""

with open("/tmp/viz.html", "w", encoding="utf-8") as f:
    f.write(VIZ_HTML)

with sync_playwright() as p:
    b = p.chromium.launch(headless=True, executable_path="/usr/bin/chromium",
                          args=["--no-sandbox", "--disable-dev-shm-usage"])
    for html, name, w, h in [("/tmp/seq.html", "图2-1_闭环时序图.png", 1120, 640),
                             ("/tmp/viz.html", "图2-4_RRF融合可视化.png", 1120, 560)]:
        pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=2)
        pg.goto("file://" + html)
        pg.wait_for_timeout(400)
        pg.screenshot(path=os.path.join(OUT, name), full_page=True)
        print("已生成:", name)
        pg.close()
    b.close()
