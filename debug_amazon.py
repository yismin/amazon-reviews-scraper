"""
Diagnostic script for Amazon reviews scraping issue.
Read-only research — does not modify any project files.
"""

import time
import undetected_chromedriver as uc
from selenium_stealth import stealth
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

TARGET_URL = (
    "https://www.amazon.com/product-reviews/B07GBJLFFQ"
    "?ie=UTF8&reviewerType=all_reviews&sortBy=recent"
)

def main():
    print("=" * 60)
    print("Amazon Reviews Diagnostic Script")
    print("=" * 60)

    options = uc.ChromeOptions()
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--lang=en-US,en;q=0.9")

    print("\n[1] Launching undetected_chromedriver (version_main=146)...")
    driver = uc.Chrome(version_main=146, options=options, headless=False)

    print("[2] Applying selenium_stealth...")
    stealth(
        driver,
        languages=["en-US", "en"],
        vendor="Google Inc.",
        platform="Win32",
        webgl_vendor="Intel Inc.",
        renderer="Intel Iris OpenGL Engine",
        fix_hairline=True,
    )

    print(f"\n[3] Navigating to: {TARGET_URL}")
    driver.get(TARGET_URL)

    print("[4] Waiting 8 seconds for page to load...")
    time.sleep(8)

    # ------------------------------------------------------------------ #
    # Section A — URL check
    # ------------------------------------------------------------------ #
    current_url = driver.current_url
    print("\n" + "=" * 60)
    print("A) URL INFORMATION")
    print("=" * 60)
    print(f"  Requested : {TARGET_URL}")
    print(f"  Current   : {current_url}")
    url_match = TARGET_URL.split("?")[0] in current_url
    print(f"  Base URL match: {url_match}")
    if not url_match:
        print("  *** REDIRECT DETECTED — bot throttling or CAPTCHA likely ***")

    # ------------------------------------------------------------------ #
    # Section B — Review elements
    # ------------------------------------------------------------------ #
    print("\n" + "=" * 60)
    print("B) REVIEW ELEMENTS  [data-hook='review']")
    print("=" * 60)
    reviews = driver.find_elements(By.CSS_SELECTOR, "[data-hook='review']")
    print(f"  Count: {len(reviews)}")

    if reviews:
        parent = reviews[0].find_element(By.XPATH, "..")
        print(f"  Parent container id    : {parent.get_attribute('id')}")
        print(f"  Parent container class : {parent.get_attribute('class')}")
    else:
        print("  No review elements found — possible CAPTCHA / redirect.")

    # ------------------------------------------------------------------ #
    # Section C — Pagination bar  (#cm_cr-pagination_bar)
    # ------------------------------------------------------------------ #
    print("\n" + "=" * 60)
    print("C) PAGINATION BAR  (#cm_cr-pagination_bar)")
    print("=" * 60)

    # li.a-last
    try:
        a_last = driver.find_element(By.CSS_SELECTOR, "li.a-last")
        print("\n  [li.a-last] outerHTML:")
        print(a_last.get_attribute("outerHTML"))
    except Exception:
        print("  li.a-last — NOT FOUND")

    # All links inside the pagination bar
    try:
        pagination = driver.find_element(By.CSS_SELECTOR, "#cm_cr-pagination_bar")
        links = pagination.find_elements(By.TAG_NAME, "a")
        print(f"\n  Links inside #cm_cr-pagination_bar ({len(links)} total):")
        for lnk in links:
            href = lnk.get_attribute("href")
            text = lnk.text.strip()
            dh   = lnk.get_attribute("data-hook")
            print(f"    text='{text}' | data-hook='{dh}' | href={href}")
        print("\n  Full outerHTML of #cm_cr-pagination_bar:")
        print(pagination.get_attribute("outerHTML"))
    except Exception as exc:
        print(f"  #cm_cr-pagination_bar — NOT FOUND ({exc})")

    # ------------------------------------------------------------------ #
    # Section D — "more review" / "show" text elements + data-hook attrs
    # ------------------------------------------------------------------ #
    print("\n" + "=" * 60)
    print("D) ELEMENTS WITH TEXT 'more review' OR 'show'")
    print("=" * 60)
    try:
        more_els = driver.find_elements(
            By.XPATH,
            "//*[contains(translate(text(),'ABCDEFGHIJKLMNOPQRSTUVWXYZ',"
            "'abcdefghijklmnopqrstuvwxyz'),'more review') or "
            "contains(translate(text(),'ABCDEFGHIJKLMNOPQRSTUVWXYZ',"
            "'abcdefghijklmnopqrstuvwxyz'),'show')]"
        )
        print(f"  Found {len(more_els)} matching element(s):")
        for el in more_els[:20]:  # cap at 20 to avoid noise
            tag  = el.tag_name
            txt  = el.text.strip()[:120]
            dh   = el.get_attribute("data-hook")
            cls  = el.get_attribute("class")
            eid  = el.get_attribute("id")
            print(f"    <{tag}> id='{eid}' class='{cls}' data-hook='{dh}' | text='{txt}'")
    except Exception as exc:
        print(f"  Error: {exc}")

    # ------------------------------------------------------------------ #
    # Section E — Scroll and check dynamic load elements
    # ------------------------------------------------------------------ #
    print("\n" + "=" * 60)
    print("E) WAITING 3s THEN SCROLLING TO BOTTOM")
    print("=" * 60)
    time.sleep(3)
    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
    time.sleep(2)
    print("  Scrolled to bottom.")

    # ------------------------------------------------------------------ #
    # Section F — data-hook containing load/more/next/pagination
    # ------------------------------------------------------------------ #
    print("\n" + "=" * 60)
    print("F) data-hook CONTAINING 'load', 'more', 'next', OR 'pagination'")
    print("=" * 60)
    keywords = ["load", "more", "next", "pagination"]
    for kw in keywords:
        els = driver.find_elements(
            By.CSS_SELECTOR, f"[data-hook*='{kw}']"
        )
        if els:
            print(f"\n  keyword='{kw}'  ({len(els)} element(s)):")
            for el in els:
                print(f"\n    outerHTML:\n{el.get_attribute('outerHTML')}")
        else:
            print(f"\n  keyword='{kw}'  — none found")

    # ------------------------------------------------------------------ #
    # Section G — Page title / CAPTCHA check
    # ------------------------------------------------------------------ #
    print("\n" + "=" * 60)
    print("G) PAGE TITLE / CAPTCHA CHECK")
    print("=" * 60)
    print(f"  Page title: {driver.title}")
    page_src_lower = driver.page_source.lower()
    captcha_present = "captcha" in page_src_lower or "robot check" in page_src_lower
    print(f"  CAPTCHA / Robot-check detected: {captcha_present}")

    print("\n" + "=" * 60)
    print("Diagnostic complete. Closing browser.")
    print("=" * 60)
    driver.quit()


if __name__ == "__main__":
    main()
