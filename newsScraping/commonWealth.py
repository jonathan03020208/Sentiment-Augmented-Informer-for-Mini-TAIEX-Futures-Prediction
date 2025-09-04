import time
import csv
from selenium import webdriver
from selenium.webdriver.common.by import By
from datetime import datetime
from selenium.webdriver.chrome.service import Service as ChromeService
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException

# Set up the Selenium WebDriver
chrome_options = Options()
chrome_options.add_argument("--ignore-certificate-errors")
chrome_options.add_argument("--log-level=3")
chrome_options.add_argument("--silent")
# chrome_options.add_argument("--headless")  # Uncomment if you want to run headless
chrome_options.add_argument('--no-sandbox')
chrome_options.add_experimental_option("debuggerAddress", "127.0.0.1:9222") ## run below in cmd first
#"C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir="%UserProfile%\Desktop\Chrome"

driver = webdriver.Chrome(service=ChromeService(ChromeDriverManager().install()), options=chrome_options)

# Define the base URL and total number of pages
base_url = "https://www.cw.com.tw/masterChannel.action?idMasterChannel=8&page={pageNumber}"
max_pages = 910

# Open a file to store the results
combined_file = "天下雜誌.tsv"
with open(combined_file, mode="w", newline="", encoding="utf-8") as combined:
    combined_writer = csv.writer(combined, delimiter="\t")
    combined_writer.writerow(["Date", "Title"])  # Header for combined file
       
    max_retries = 10
    # Loop through each page
    for page in range(1, max_pages + 1):
        try:
            driver.get(base_url.format(pageNumber=page))
            time.sleep(1)  # Give time for the page to load
            articles = driver.find_elements(By.CSS_SELECTOR, "div.caption")
            if articles:
                print(f"{len(articles)} articles found on page {page}")
            else:
                raise TimeoutException("No articles loaded, need refresh")

        except TimeoutException:
            # Retry loop with refresh
            success = False
            attempt = 0
            while not success:
                try:
                    print(f"Retrying page {page} (Attempt {attempt + 1} )...")
                    driver.refresh()
                    time.sleep(2)  # Allow time for the page to load again
                    articles = driver.find_elements(By.CSS_SELECTOR, "div.caption")

                    if articles:
                        success = True
                        print(f"{len(articles)} articles found on page {page} after retrying.")
                        break  # Exit the retry loop if successful

                except TimeoutException:
                    continue  # Retry refresh on timeout

            if not success:
                print(f"Skipping page {page} after {retries} attempts.")
                continue  # Skip to the next page if max retries reached
        start = time.time()
        # Wait until the article elements are present (no timeout)
        while True:
            try:
                articles = driver.find_elements(By.CSS_SELECTOR, "div.caption")
                if articles:
                    break  # Exit loop if articles are found
                print("can't find article, reloading")
            except Exception as e:
                print(f"Error finding articles on page {page}: {e}")

            # Optional: You can add a small sleep to avoid rapid requests
            time.sleep(0.5)
        print(f"{len(articles)} articles found on page {page}")
        # Extract title and date for each article
        for article in articles:
            try:
                # Title
                title_element = article.find_element(By.TAG_NAME, "h3").find_element(By.TAG_NAME, "a")
                title = title_element.text

                # Date
                date_text = article.find_element(By.TAG_NAME, "time").text
                formatted_date = datetime.strptime(date_text.strip(), "%Y-%m-%d").strftime("%Y/%m/%d")

                # Write to the combined file
                combined_writer.writerow([formatted_date, title])

            except Exception as e:
                print(f"Error processing article on page {page}: {e}")

        print(f"Page {page} processed. {time.time()-start} seconds")
        time.sleep(1)

print("Scraping completed. Data saved in the combined TSV file.")

# Close the browser after scraping
driver.quit()
