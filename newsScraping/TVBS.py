import time
import csv
from selenium import webdriver
from selenium.webdriver.chrome.service import Service as ChromeService
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from datetime import datetime, timedelta

# Set up the Selenium WebDriver
chrome_options = Options()
chrome_options.add_argument("--ignore-certificate-errors")
chrome_options.add_argument("--log-level=3")
chrome_options.add_argument("--silent")
#chrome_options.add_argument("--headless")
chrome_options.add_argument("--timeout=60")
chrome_options.add_argument('--no-sandbox')
driver = webdriver.Chrome(service=ChromeService(ChromeDriverManager().install()), options=chrome_options)

# Define the CSV file to save the results
csv_file = "tvbs財經要聞.tsv"

# Create and open the CSV file for writing
with open(csv_file, mode="w", newline="", encoding="utf-8") as file:
    writer = csv.writer(file, delimiter="\t")
    writer.writerow(["Date", "Title"])  # Write the header with Date first

    # Loop through each page
    for page in range(1, 136):  # Pages 1 to 135
        # Navigate to the URL of each page
        driver.get(f"https://news.tvbs.com.tw/pack/packdetail/732/{page}")
        
        # Give the page some time to load
        time.sleep(2)  # Adjust if necessary based on network speed

        # Find all article elements on the page
        articles = driver.find_elements(By.CSS_SELECTOR, "div.txt_box")

        # Extract date and title for each article
        for article in articles:
            # Title
            title = article.find_element(By.CSS_SELECTOR, "h2.txt").text

            # Date: determine format and convert to yyyy/mm/dd
            date_text = article.find_element(By.CSS_SELECTOR, "div.time").text

            if "小時前" in date_text:  # "X hours ago"
                hours_ago = int(date_text.replace("小時前", "").strip())
                article_date = datetime.now() - timedelta(hours=hours_ago)

            elif "天前" in date_text:  # "X days ago"
                days_ago = int(date_text.replace("天前", "").strip())
                article_date = datetime.now() - timedelta(days=days_ago)

            else:
                # Already in yyyy/mm/dd format
                date_only = date_text.split(" ")[0]
                article_date = datetime.strptime(date_only, "%Y/%m/%d")

            # Format date to yyyy/mm/dd
            formatted_date = article_date.strftime("%Y/%m/%d")

            # Write date and title to the CSV file with Date first
            writer.writerow([formatted_date, title])

        print(f"Page {page} processed.")

# Close the browser after scraping
driver.quit()

print("Scraping completed, data saved to tvbs_articles.csv")
