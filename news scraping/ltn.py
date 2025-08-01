from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service as ChromeService
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import pandas as pd
import time
from datetime import datetime
import csv

def scrape_ltn_news(url):
    chrome_options = Options()
    chrome_options.add_argument("--ignore-certificate-errors")
    chrome_options.add_argument("--log-level=3")
    chrome_options.add_argument("--silent")
    chrome_options.add_argument("--timeout=60")
    chrome_options.add_argument('--no-sandbox')
    driver = webdriver.Chrome(service=ChromeService(ChromeDriverManager().install()), options=chrome_options)
    driver.get(url)

    # Scroll down the page to load more articles
    last_height = driver.execute_script("return document.body.scrollHeight")
    while True:
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(2)
        new_height = driver.execute_script("return document.body.scrollHeight")
        if new_height == last_height:
            break
        last_height = new_height

    # Extract article titles and dates
    article_divs = driver.find_elements(By.CSS_SELECTOR, "div.tit")
    data = []
    for article_div in article_divs:
        try:
            date_element = article_div.find_element(By.CSS_SELECTOR, "font.newstime")
            date_str = date_element.text.split(" ")[0]
            title_element = article_div.find_element(By.CSS_SELECTOR, "h3.newstitle")
            title = title_element.text
            print(date_str, title)
            data.append([date_str, title])
        except Exception as e:
            print(f"Error processing article: {str(e)}")
            continue

    driver.quit()
    return data

# Scrape the news articles
data = scrape_ltn_news("https://ec.ltn.com.tw/list/securities")

# Save the data to a TSV file
with open("自由時報.tsv", mode='w', newline='', encoding='utf-8') as file:
    writer = csv.writer(file, delimiter='\t')
    writer.writerow(['Date', 'Title'])
    writer.writerows(data)

print(f"Saved {len(data)} articles to 自由時報.tsv")