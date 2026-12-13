"""실행 중인 Compose 데모에서 브라우저로 실제 검색 흐름을 확인한다."""

from playwright.sync_api import sync_playwright, expect


def check(page):
    page.goto("http://127.0.0.1:18001/")
    expect(page.locator(".motto")).to_have_text("외대를 만나면 세계가 보인다")
    expect(page.locator("#topics")).to_be_visible()
    box = page.locator(".field").bounding_box()
    for axis, dimension in (("x", "width"), ("y", "height")):
        center = box[axis] + box[dimension] / 2
        assert abs(center - page.viewport_size[dimension] / 2) <= 1
    assert page.locator(".brand img").evaluate("img => img.naturalWidth > 0")
    page.locator("#guide").click()
    expect(page.locator("dialog")).to_be_visible()
    page.keyboard.press("Escape")
    page.locator("#q").fill("메모")
    page.locator("#suggestions a").first.click()
    expect(page.locator("article").first).to_contain_text("가상 메모리")
    page.locator("article button").first.click()
    page.get_by_text("저장한 문서", exact=True).click()
    expect(page.locator("article")).to_have_count(1)
    page.locator("article button").click()
    expect(page.locator("article")).to_have_count(0)
    page.locator("#q").fill("검색 메모리 반도체 데이터베이스 검색엔진 자연어")
    page.locator("#q").press("Enter")
    expect(page.locator("#notice")).to_contain_text("결과가 없습니다")
    page.locator("#mode").select_option("OR")
    page.get_by_text("다음", exact=True).click()
    expect(page.locator("article").first).to_be_visible()
    assert "page=2" in page.url
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        for width in (375, 1280):
            check(browser.new_page(viewport={"width": width, "height": 800}))
        browser.close()
