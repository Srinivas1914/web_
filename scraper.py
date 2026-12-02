"""Scraping + cleaning logic for books.toscrape.com (a practice site that allows scraping)."""
import time
from urllib.parse import urljoin

import pandas as pd
import requests
from bs4 import BeautifulSoup

START_URL = "https://books.toscrape.com/catalogue/page-1.html"
HEADERS = {"User-Agent": "Mozilla/5.0 (learning-project scraper)"}
RATING_MAP = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}


def http_get(url: str) -> str:
    """Download one page and return its HTML text."""
    resp = requests.get(url, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    resp.encoding = "utf-8"
    return resp.text


def scrape_books(pages: int, delay: float = 0.3) -> list[dict]:
    """Scrape `pages` listing pages, following the 'next' link (pagination)."""
    books, url, done = [], START_URL, 0
    while url and done < pages:
        soup = BeautifulSoup(http_get(url), "html.parser")

        for card in soup.select("article.product_pod"):
            link = card.select_one("h3 a")
            price = card.select_one("p.price_color")
            rating = card.select_one("p.star-rating")
            stock = card.select_one("p.availability")
            books.append(
                {
                    "title": link.get("title") if link else None,
                    "price": price.get_text(strip=True) if price else None,
                    "rating": rating["class"][1] if rating and len(rating["class"]) > 1 else None,
                    "availability": stock.get_text(strip=True) if stock else None,
                    "url": urljoin(url, link["href"]) if link else None,
                }
            )

        done += 1
        nxt = soup.select_one("li.next a")
        url = urljoin(url, nxt["href"]) if nxt else None
        if url and done < pages:
            time.sleep(delay)  # be polite to the server
    return books


def clean_books(raw: list[dict]) -> tuple[pd.DataFrame, dict]:
    """Clean with pandas. Returns (dataframe, report of what was changed)."""
    df = pd.DataFrame(raw, columns=["title", "price", "rating", "availability", "url"])
    scraped = len(df)

    df = df.drop_duplicates(subset=["title", "url"]).copy()
    duplicates_removed = scraped - len(df)

    # Convert price "£51.77" -> 51.77 and rating "Three" -> 3
    df["price"] = pd.to_numeric(df["price"].str.replace(r"[^\d.]", "", regex=True), errors="coerce")
    df["rating"] = df["rating"].map(RATING_MAP)

    # Missing values
    before = len(df)
    df = df.dropna(subset=["title"])
    rows_dropped = before - len(df)
    prices_filled = int(df["price"].isna().sum())
    ratings_filled = int(df["rating"].isna().sum())
    if prices_filled:
        df["price"] = df["price"].fillna(df["price"].median())
    df["rating"] = df["rating"].fillna(0).astype(int)
    df["availability"] = df["availability"].fillna("Unknown")
    df["in_stock"] = df["availability"].str.contains("In stock", case=False)

    df = df.reset_index(drop=True)
    report = {
        "scraped": scraped,
        "duplicates_removed": duplicates_removed,
        "rows_dropped": rows_dropped,
        "prices_filled": prices_filled,
        "ratings_filled": ratings_filled,
        "final": len(df),
    }
    return df, report


def build_stats(df: pd.DataFrame) -> dict:
    """Numbers used by the dashboard cards and charts."""
    if df.empty:
        return {"total": 0, "avg_price": 0, "avg_rating": 0, "in_stock": 0,
                "rating_counts": [0] * 5, "price_labels": [], "price_counts": []}

    rating_counts = [int((df["rating"] == r).sum()) for r in range(1, 6)]
    bins = list(range(0, 70, 10))  # £0-10 ... £50-60
    labels = [f"£{a}-{b}" for a, b in zip(bins[:-1], bins[1:])]
    cut = pd.cut(df["price"], bins=bins + [float("inf")], right=False)
    counts = cut.value_counts(sort=False).tolist()
    labels.append("£60+")
    return {
        "total": int(len(df)),
        "avg_price": round(float(df["price"].mean()), 2),
        "avg_rating": round(float(df["rating"].mean()), 2),
        "in_stock": int(df["in_stock"].sum()),
        "rating_counts": rating_counts,
        "price_labels": labels,
        "price_counts": [int(c) for c in counts],
    }
