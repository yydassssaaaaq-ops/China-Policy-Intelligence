"""用独立 Chromium 验收首案界面。可选位置参数是已部署的图谱网址。"""
import argparse
from pathlib import Path

LOCAL = (Path(__file__).resolve().parents[1] / "graph-viewer/index.html").as_uri()


def check_cards(page):
    assert page.evaluate("""() => {
        const boxes = [...document.querySelectorAll('.node,.wire rect')].map(n => n.getBoundingClientRect());
        return boxes.length > 0 && boxes.every((a,i) =>
            boxes.slice(i+1).every(b => a.right <= b.left || a.left >= b.right ||
                a.bottom <= b.top || a.top >= b.bottom));
    }"""), "节点卡片或关系标签互相遮挡"
    assert page.evaluate("document.body.scrollWidth <= innerWidth"), "页面有横向溢出"


def run(browser, url, width, height):
    mobile = width < 781
    page = browser.new_page(viewport={"width": width, "height": height}, has_touch=mobile)
    page.set_default_timeout(6000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url.split("#")[0] + "#con-retail")
    find = page.locator
    click = page.click
    find('.node.anchor[data-node="con-retail"]').wait_for()
    check_cards(page)
    total, edges = page.evaluate("[GRAPH.nodes.length, GRAPH.edges.length]")
    if mobile:
        find(".node.anchor").tap()
    assert find("#detail .steps li").count() >= 2
    click('[data-act="raw"]')
    assert "con-retail" in find("#dialog pre").inner_text()
    page.keyboard.press("Escape")
    click('[data-tab="sources"]')
    assert find('.source a[href^="https://"]').count() > 0
    click('[data-act="up"]')
    assert find('[data-node="src-tax31"]').count() == 1
    check_cards(page)
    click('[data-act="back"]')
    click('[data-highlight="no"]')
    assert find(".wire.no.bright").count() and find(".wire.yes.dim").count()
    find(".wire.no text").first.click()
    assert "研究依据" in find("#detail").inner_text()
    click('[data-act="node-detail"]')
    click('[data-act="expand"]')
    assert find('[data-node="src-tax31"]').count() == 1
    click('[data-act="reset"]')
    click('[data-node="pol-tax31"]')
    click('[data-act="down"]')
    assert find('[data-node="ind-jewelry"]').count() and find('[data-node="co-ctf"]').count()
    check_cards(page)
    click('[data-mode="all"]')
    click('[data-act="sources"]')
    assert find(".node").count() == total and find(".wire").count() == edges
    check_cards(page)
    for key, value in (("type", "政策"), ("strength", "官方原文"), ("grade", "A")):
        click(f'[data-key="{key}"]')
        find(f'input[data-filter="{key}"][value="{value}"]').check()
        page.keyboard.press("Escape")
    keys = page.evaluate("""() => Array.from(document.querySelectorAll('.node'),
        card => GRAPH.nodes.find(n => n.id === card.dataset.node))""")
    assert keys and all(n["type"] == "政策" and n["grade"] == "A" and n["strength"] == "官方原文" for n in keys)
    click('[data-act="reset"]')
    before = find("#period").inner_text()
    find("#end").press("ArrowLeft")
    assert find("#period").inner_text() != before
    click('[data-act="dates"]')
    assert find("#period").inner_text() == before
    scale = find("#scale").inner_text()
    click('[data-act="plus"]')
    assert find("#scale").inner_text() != scale
    click('[data-act="fit"]')
    click('[data-act="conclusions"]')
    assert find('#hits [data-go="con-retail"]').count()
    page.keyboard.press("Escape")
    page.keyboard.press("/")
    find("#search").fill("01929")
    click('#hits [data-go="co-ctf"]')
    assert "市场反应" in find("#detail").inner_text()
    assert page.url.endswith("#co-ctf")
    assert not errors, errors
    print(f"通过 {width}×{height}，全库 {total} 节点，{edges} 条有向关联")
    page.close()


if __name__ == "__main__":
    from playwright.sync_api import sync_playwright

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", nargs="?", default=LOCAL)
    args = parser.parse_args()
    with sync_playwright() as playwright:
        chromium = playwright.chromium.launch()
        for size in ((1440, 900), (390, 844)):
            run(chromium, args.url, *size)
        chromium.close()
