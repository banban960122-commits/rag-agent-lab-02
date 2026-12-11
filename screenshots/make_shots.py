# -*- coding: utf-8 -*-
"""后台截图：真实前端控制台、Swagger 接口、新课程、时序图、RRF 可视化、加分题对比。"""
import os, json
from playwright.sync_api import sync_playwright

OUT = "/workspace/rag-lab/screenshots"
os.makedirs(OUT, exist_ok=True)
BASE = "http://127.0.0.1:8080/index.html"
API = "http://127.0.0.1:8000"

with sync_playwright() as p:
    b = p.chromium.launch(headless=True, executable_path="/usr/bin/chromium",
                          args=["--no-sandbox", "--disable-dev-shm-usage"])

    def shot(name, page, full=True):
        page.wait_for_timeout(600)
        path = os.path.join(OUT, name)
        page.screenshot(path=path, full_page=full)
        print("已生成:", name)

    # 图 2-2：四模式检索 sources/signals（hybrid 默认）
    pg = b.new_page(viewport={"width": 1120, "height": 900}, device_scale_factor=2)
    pg.goto(BASE); pg.wait_for_timeout(900)
    shot("图2-2_四模式检索_sources_signals.png", pg)

    # 图 2-2b：切换 bm25 模式
    pg.select_option("#mode", "bm25")
    pg.click("button")
    pg.wait_for_timeout(500)
    shot("图2-2b_bm25模式检索.png", pg)

    # 图 2-3：新课程学科下拉 + 检索命中新知识点
    pg.select_option("#subject", "mycourse")
    pg.fill("#q", "二叉搜索树中序遍历有序")
    pg.select_option("#mode", "hybrid")
    pg.click("button")
    pg.wait_for_timeout(500)
    shot("图2-3_新课程下拉与检索命中.png", pg)
    pg.close()

    # Swagger /docs：展开 POST /api/search
    pg = b.new_page(viewport={"width": 1120, "height": 900}, device_scale_factor=2)
    pg.goto(API + "/docs"); pg.wait_for_timeout(1500)
    # 展开 search 接口
    try:
        pg.click("#operations-search-post_api_search button.opblock-summary-control")
        pg.wait_for_timeout(400)
    except Exception as e:
        print("展开search接口:", e)
    shot("图2-2c_Swagger接口文档.png", pg, full=False)
    pg.close()

    b.close()
print("浏览器截图完成")
