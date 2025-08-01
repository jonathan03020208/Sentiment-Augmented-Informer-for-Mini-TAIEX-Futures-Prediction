import csv
from selenium import webdriver
from selenium.webdriver.common.by import By
from datetime import datetime
from selenium.webdriver.chrome.service import Service as ChromeService
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# Set up the Selenium WebDriver
chrome_options = Options()
chrome_options.add_argument("--ignore-certificate-errors")
chrome_options.add_argument("--log-level=3")
chrome_options.add_argument("--silent")
# chrome_options.add_argument("--headless")  # Uncomment if you want to run headless
chrome_options.add_argument("--timeout=60")
chrome_options.add_argument('--no-sandbox')
driver = webdriver.Chrome(service=ChromeService(ChromeDriverManager().install()), options=chrome_options)

# Define the base URL and total number of pages
base_url = "https://news.ttv.com.tw/category/%E8%B2%A1%E7%B6%93?page="
max_pages = 207

# Open a file to store the results
combined_file = "台視新聞網.tsv"
with open(combined_file, mode="w", newline="", encoding="utf-8") as combined:
    combined_writer = csv.writer(combined, delimiter="\t")
    combined_writer.writerow(["Date", "Title"])  # Header for combined file

    # Loop through each page
    for page in range(1, max_pages + 1):
        # Navigate to each page
        driver.get(f"{base_url}{page}")

        # Wait until the article elements are present
        try:
            WebDriverWait(driver, 10).until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, "div.content")))
        except Exception as e:
            print(f"Timeout or error waiting for page {page}: {e}")
            continue  # Skip to the next page if it fails

        # Find all article elements on the page
        articles = driver.find_elements(By.CSS_SELECTOR, "div.content")[2:]

        # Extract title and date for each article

        for article in articles:

            # Title
            title = article.find_element(By.CLASS_NAME, "title").text
            #print(title)
            # Date - Safely access the time element
            date_text = article.find_elements(By.CLASS_NAME, "time")

            if len(date_text) == 0:
                continue
            #for d in date_text:
                #print(d.text)
            
            # Extract only the date part (ignoring time)
            date_str = date_text[0].text.split()[0]  # This should give us the 'YYYY.MM.DD' part
            
            # Convert to desired format
            formatted_date = datetime.strptime(date_str, "%Y.%m.%d").strftime("%Y/%m/%d")
            print(formatted_date, title)

            # Write to the combined file
            combined_writer.writerow([formatted_date, title])

            #except Exception as e:
                #print(f"Error processing article on page {page}: {e}")

        print(f"Page {page} processed.")

print("Scraping completed. Data saved in the combined TSV file.")

# Close the browser after scraping
driver.quit()
