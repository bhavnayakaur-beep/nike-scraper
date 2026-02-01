from playwright.sync_api import sync_playwright, TimeoutError
import pandas as pd
import time

# ------------------------------
# CONFIGURATION
# ------------------------------

MAX_PRODUCTS = None  # For testing, set a number like 50. For full scrape, set None.
RETRY_COUNT = 2      # Number of retries for network failures

# ------------------------------
# HELPER FUNCTIONS
# ------------------------------

def scroll_page(page):
    """Scroll to bottom to load all products"""
    previous_height = None
    while True:
        page.evaluate("window.scrollBy(0, document.body.scrollHeight)")
        time.sleep(1.5)
        current_height = page.evaluate("document.body.scrollHeight")
        if current_height == previous_height:
            break
        previous_height = current_height

def extract_text(element, selector):
    """Return text if selector exists, else empty string"""
    try:
        return element.query_selector(selector).inner_text().strip()
    except:
        return ""

def extract_attr(element, selector, attr):
    """Return attribute value if selector exists, else empty string"""
    try:
        return element.query_selector(selector).get_attribute(attr)
    except:
        return ""

# ------------------------------
# MAIN SCRIPT
# ------------------------------

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()

    # Open main Nike page
    page.goto("https://www.nike.com/ph/w", wait_until="domcontentloaded", timeout=60000)
    scroll_page(page)

    # Collect product URLs
    product_elements = page.query_selector_all("a[href*='/t/']")
    product_urls = set()
    for el in product_elements:
        href = el.get_attribute("href")
        if href and href.startswith("https://www.nike.com"):
            product_urls.add(href)

    print(f"Total products loaded on page: {len(product_elements)}")
    print(f"Unique product URLs collected: {len(product_urls)}")

    # Limit products for testing
    product_urls_list = list(product_urls)
    if MAX_PRODUCTS is not None:
        product_urls_list = product_urls_list[:MAX_PRODUCTS]

    # List to hold scraped products
    products_data = []
    skipped_count = 0

    for index, url in enumerate(product_urls_list, start=1):
        print(f"Scraping product {index}/{len(product_urls_list)}")
        success = False

        for attempt in range(RETRY_COUNT):
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=40000)
                page.wait_for_timeout(2000)  # 2-second delay

                # Scrape fields
                Product_URL = url
                Product_Image_URL = extract_attr(page, "img", "src")
                Product_Tagging = extract_text(page, "div[data-test='product-badge']") or ""
                Product_Name = extract_text(page, "h1")
                Product_Description = extract_text(page, "p[data-test='product-description']")
                Original_Price = extract_text(page, "div[data-test='product-price'] span[data-test='price']")
                Discount_Price = extract_text(page, "div[data-test='product-price'] span[data-test='sale-price']") or ""
                Sizes_Available = ", ".join([s.inner_text().strip() for s in page.query_selector_all("div[data-test='size-selector'] span")])
                Vouchers = ""
                Available_Colors = ", ".join([c.get_attribute("title") for c in page.query_selector_all("ul[data-test='color-options'] li")])
                Color_Shown = extract_attr(page, "img", "alt")
                Style_Code = extract_text(page, "div[data-test='style-code']")
                Rating_Score = extract_text(page, "span[data-test='rating']") or "0"
                Review_Count = extract_text(page, "span[data-test='review-count']") or "0"

                # Append to list
                products_data.append({
                    "Product_URL": Product_URL,
                    "Product_Image_URL": Product_Image_URL,
                    "Product_Tagging": Product_Tagging,
                    "Product_Name": Product_Name,
                    "Product_Description": Product_Description,
                    "Original_Price": Original_Price,
                    "Discount_Price": Discount_Price,
                    "Sizes_Available": Sizes_Available,
                    "Vouchers": Vouchers,
                    "Available_Colors": Available_Colors,
                    "Color_Shown": Color_Shown,
                    "Style_Code": Style_Code,
                    "Rating_Score": Rating_Score,
                    "Review_Count": Review_Count
                })

                success = True
                break  # Exit retry loop

            except TimeoutError:
                print(f"Attempt {attempt+1} failed for {url} (timeout)")
                time.sleep(2)  # wait before retry

            except Exception as e:
                print(f"Attempt {attempt+1} failed for {url}: {e}")
                time.sleep(2)

        if not success:
            skipped_count += 1
            print(f"Skipped {url} after {RETRY_COUNT} attempts")

    browser.close()

    # Save main CSV
    df = pd.DataFrame(products_data)
    df.to_csv("nike_products.csv", index=False)
    print(f"Total products skipped due to errors: {skipped_count}")
    print("Saved nike_products.csv")

    # ------------------------------
    # Analytical Part
    # ------------------------------

    if not df.empty:
        # Convert Discount_Price to numeric
        df["Discount_Price_Num"] = df["Discount_Price"].str.replace(r"[^\d.]", "", regex=True)
        df["Discount_Price_Num"] = pd.to_numeric(df["Discount_Price_Num"], errors="coerce").fillna(0)

        # Top 10 most expensive
        top10 = df.sort_values(by="Discount_Price_Num", ascending=False).head(10)
        print("\nTop 10 Most Expensive Products (Discount Price):")
        for idx, row in top10.iterrows():
            print(f"{row['Product_Name']} - {row['Discount_Price']} - {row['Product_URL']}")

        # Top 20 rating & review
        df["Rating_Score_Num"] = pd.to_numeric(df["Rating_Score"], errors="coerce").fillna(0)
        df["Review_Count_Num"] = df["Review_Count"].str.replace(r"[^\d]", "", regex=True)
        df["Review_Count_Num"] = pd.to_numeric(df["Review_Count_Num"], errors="coerce").fillna(0)

        eligible = df[df["Review_Count_Num"] > 150]
        eligible = eligible.sort_values(by=["Rating_Score_Num", "Review_Count_Num"], ascending=[False, False])
        top20 = eligible.head(20)
        top20.to_csv("top_20_rating_review.csv", index=False)
        print("Saved top_20_rating_review.csv")
    else:
        print("No products scraped. Cannot do Top 10 or Top 20 analysis.")
