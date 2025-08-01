import time
import csv
from selenium import webdriver
from selenium.webdriver.chrome.service import Service as ChromeService
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from datetime import datetime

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
csv_file = "東森財經新聞.tsv"

# Create and open the CSV file for writing
with open(csv_file, mode="w", newline="", encoding="utf-8") as file:
    writer = csv.writer(file, delimiter="\t")
    writer.writerow(["Date", "Title"])  # Write the header

    # Loop through each page
    for page in range(1, 4548):  # Pages 1 to 4547
        # Navigate to the URL of each page
        driver.get(f"https://fnc.ebc.net.tw/fncnews?page={page}")
        
        # Give the page some time to load
        time.sleep(1)  # Adjust if necessary based on network speed

        # Find all article elements on the page
        articles = driver.find_elements(By.CSS_SELECTOR, "a[data-title]")

        # Extract title and date for each article
        for article in articles:
            title = article.get_attribute("data-title")
            date_text = article.find_element(By.CSS_SELECTOR, "span.small-gray-text").text

            # Extract only the date portion and format it to yyyy/mm/dd
            date_only = date_text.split(" ")[0].strip("()")  # Removes parentheses
            date = datetime.strptime(date_only, "%Y/%m/%d").strftime("%Y/%m/%d")

            # Write title and date to the CSV file
            writer.writerow([date, title])

        print(f"Page {page} processed.")

# Close the browser after scraping
driver.quit()

print("Scraping completed, data saved to articles.csv")
