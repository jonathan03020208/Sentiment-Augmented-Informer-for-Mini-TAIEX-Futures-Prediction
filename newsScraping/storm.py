import time
import csv
from selenium import webdriver
from selenium.webdriver.common.by import By
from datetime import datetime
from selenium.webdriver.chrome.service import Service as ChromeService
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options

# Set up the Selenium WebDriver
chrome_options = Options()
chrome_options.add_argument("--ignore-certificate-errors")
chrome_options.add_argument("--log-level=3")
chrome_options.add_argument("--silent")
#chrome_options.add_argument("--headless")
chrome_options.add_argument("--timeout=60")
chrome_options.add_argument('--no-sandbox')
driver = webdriver.Chrome(service=ChromeService(ChromeDriverManager().install()), options=chrome_options)

# Define URLs, pages, and filenames with prefix
urls = {
    "https://www.storm.mg/category/249514": (282, "風傳媒_經濟頻道.tsv"),
    "https://www.storm.mg/macro-finance": (300, "風傳媒_財經總覽.tsv"),
    "https://www.storm.mg/business": (300, "風傳媒_商業.tsv"),
    "https://www.storm.mg/technology": (300, "風傳媒_風科技頻道.tsv"),
    "https://www.storm.mg/category/186729": (133, "風傳媒_風編輯導讀.tsv"),
    "https://www.storm.mg/personal-finance": (300, "風傳媒_下班經濟學總覽.tsv"),
}

# Collect data for combined file
combined_articles = []

# Loop over each URL and scrape data
for url, (page_count, filename) in urls.items():
    # Open a file for each URL
    with open(filename, mode="w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, delimiter="\t")
        writer.writerow(["Date", "Title"])  # Header for each file

        for page in range(1, page_count + 1):
            # Navigate to each page
            driver.get(f"{url}/{page}")

            # Allow the page to load
            time.sleep(2)

            # Find all article elements on the page
            articles = driver.find_elements(By.CSS_SELECTOR, "div.category_card.card_thumbs_left")

            # Extract title and date for each article
            for article in articles:
                try:
                    # Title
                    title = article.find_element(By.CSS_SELECTOR, "h3.card_title").text
                    
                    # Date
                    date_text = article.find_element(By.CSS_SELECTOR, "span.info_time").text
                    formatted_date = datetime.strptime(date_text.split(" ")[0], "%Y-%m-%d").strftime("%Y/%m/%d")

                    # Write to individual file
                    writer.writerow([formatted_date, title])

                    # Collect data for combined file
                    combined_articles.append((formatted_date, title))

                except Exception as e:
                    print(f"Error processing article on {url} page {page}: {e}")

            print(f"Page {page} of {url} processed.")

# Sort combined articles by date (nearest to furthest)
combined_articles.sort(key=lambda x: datetime.strptime(x[0], "%Y/%m/%d"))

# Open a combined TSV file
combined_file = "風傳媒.tsv"
with open(combined_file, mode="w", newline="", encoding="utf-8") as combined:
    combined_writer = csv.writer(combined, delimiter="\t")
    combined_writer.writerow(["Date", "Title"])

    # Write sorted articles to combined file
    for date, title in combined_articles:
        combined_writer.writerow([date, title])

print("Scraping completed. Data saved in individual and combined TSV files.")

# Close the browser after scraping
driver.quit()
