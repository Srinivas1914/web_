# Live Web Scraping Dashboard

Flask + Bootstrap 5 + Requests + BeautifulSoup + pandas.

Scrapes book data from [books.toscrape.com](https://books.toscrape.com) (a practice site that allows scraping), cleans it, shows it on a responsive dashboard, and lets you download CSV / JSON.

## Features

- Animated, responsive dashboard (desktop and mobile)
- Live scraping button, choose 3 to 50 pages (pagination is followed automatically)
- Cleaning with pandas: duplicates removed, missing values handled, price and rating converted to numbers
- Stats: total books, average price, average rating, in-stock count
- Charts: ratings and price distribution
- Searchable table of results
- Download buttons for `books.csv` and `books.json`

## How to run

```bash
# 1. (optional) virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 2. install dependencies
pip install -r requirements.txt

# 3. start the server
python app.py
```

Open http://127.0.0.1:5000 in your browser, choose the number of pages and click **Start scraping**.

Output files are saved in the `output/` folder every time you scrape.

## Project structure

```
app.py              Flask routes (dashboard, scrape API, downloads)
scraper.py          Scraping, cleaning and statistics
templates/index.html
static/css/style.css
static/js/app.js
output/             books.csv and books.json appear here
requirements.txt
```

## Notes

- The page loads Bootstrap and Chart.js from a CDN, so you need an internet connection.
- Scraping 50 pages takes about 20 to 30 seconds because the code waits briefly between requests.
