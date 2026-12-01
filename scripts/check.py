#!/usr/bin/env python3
"""浏览器验收（需要 pip install playwright && playwright install chromium）
  python check.py out.html
逐章打开、检查报错与横向溢出、验证抽屉和面板手势、深色模式、检索，并在 shots/ 保存截图。
"""
import asyncio, json, pathlib, re, sys
from playwright.async_api import async_playwright


async def main(path):
    html = pathlib.Path(path).resolve()
    data = json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>', html.read_text(encoding="utf-8"), re.S).group(1))
    shots = pathlib.Path("shots")
    shots.mkdir(exist_ok=True)
    fails = []

    def expect(ok, what):
        print("通过" if ok else "失败", "·", what)
        if not ok:
            fails.append(what)

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        for width, height, scheme in ((390, 844, "light"), (320, 640, "dark"), (1280, 900, "light")):
            page = await browser.new_page(viewport={"width": width, "height": height}, color_scheme=scheme, has_touch=True)
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("console", lambda m: m.type in ("error", "warning") and errors.append(m.text))
            await page.goto(html.as_uri())
            await page.wait_for_timeout(1500)
            await page.screenshot(path=str(shots / ("%d-home.png" % width)))
            for c in data["chapters"]:
                await page.evaluate("id => location.hash = id", c["id"])
                await page.wait_for_timeout(1300)
                r = await page.evaluate("""() => { const c = document.querySelector('#chat'), W = c.getBoundingClientRect();
                    return { over: c.scrollWidth - c.clientWidth, blocks: c.querySelectorAll('.body [data-k]').length,
                      broken: [...c.querySelectorAll('.note b')].filter(b => b.textContent === '渲染提示').length,
                      wide: [...c.querySelectorAll('.card,.seg')].filter(e => !e.closest('.hs') && e.offsetParent && e.getBoundingClientRect().right > W.right + 1).length } }""")
                expect(r["blocks"] > 0 and not (r["over"] or r["wide"] or r["broken"]), "%dpx 章节 %s %s" % (width, c["id"], r))
                await page.screenshot(path=str(shots / ("%d-%s.png" % (width, c["id"]))))
            has = "name => document.querySelector('#app').classList.contains(name)"
            await page.click("#newbtn")
            await page.wait_for_timeout(700)
            box = await page.locator("#app").bounding_box()
            x, y = box["x"], box["y"] + box["height"] / 2

            async def drag(x0, y0, x1, y1):
                await page.mouse.move(x0, y0)
                await page.mouse.down()
                await page.mouse.move(x1, y1, steps=8)
                await page.mouse.up()
                await page.wait_for_timeout(700)

            await drag(x + 8, y, x + box["width"] * 0.75, y)
            expect(await page.evaluate(has, "drawer"), "%dpx 左缘右滑打开抽屉" % width)
            await drag(x + box["width"] - 15, y, x + 30, y)
            expect(not await page.evaluate(has, "drawer"), "%dpx 左滑关闭抽屉" % width)
            await page.click("#plus")
            await page.wait_for_timeout(700)
            g = await page.locator("#grab").bounding_box()
            await drag(g["x"] + 60, g["y"] + 8, g["x"] + 60, g["y"] + 260)
            expect(not await page.evaluate(has, "sheet"), "%dpx 下拉关闭面板" % width)
            await page.fill("#q", data["chapters"][0]["name"] + " " + data["meta"]["title"])
            await page.press("#q", "Enter")
            await page.wait_for_timeout(1800)
            expect(await page.locator(".reply .lead").count() > 0, "%dpx 检索有回应" % width)
            expect(not errors, "%dpx 控制台无报错 %s" % (width, errors[:3]))
            await page.close()
        await browser.close()
    print("\n%s，截图在 shots/，请逐张目视检查。" % ("全部通过" if not fails else "%d 项失败" % len(fails)))
    sys.exit(1 if fails else 0)


asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "out.html"))
