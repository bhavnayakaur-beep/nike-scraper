# Nike Product Scraper

This project is a Python-based web scraper that collects product information from Nike’s website. It uses **Playwright** to navigate pages and scrape details efficiently. The scraper outputs CSV files with product data for further analysis.

---

## Features

- Scrapes Nike product pages for:
  - Product Name
  - Product URL
  - Product Image URL
  - Product Tagging (e.g., Sale, New)
  - Product Description
  - Original Price
  - Discount Price
  - Available Sizes
  - Available Colors
  - Style Code
  - Ratings and Review Counts

- Handles dynamic content by scrolling the page.
- Skips products with missing tagging or discount price.
- Saves results to:
  - `nike_products.csv` — all valid products
  - `top_20_rating_review.csv` — top products based on ratings and reviews

---

## Requirements

- Python 3.10+  
- Packages:
  - `pandas`
  - `playwright`

Install dependencies using:

```bash
pip install pandas playwright
playwright install
