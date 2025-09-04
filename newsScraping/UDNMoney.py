from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service as ChromeService
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from datetime import datetime
import csv
import time

def setup_driver():
    chrome_options = Options()
    chrome_options.add_argument("--ignore-certificate-errors")
    chrome_options.add_argument("--log-level=3")
    chrome_options.add_argument("--silent")
    chrome_options.add_argument('--no-sandbox')
    driver = webdriver.Chrome(service=ChromeService(ChromeDriverManager().install()), options=chrome_options)
    return driver

def scrape_news():
    driver = setup_driver()
    
    # Create/open TSV file with the Chinese filename
    with open('經濟日報.tsv', 'w', newline='', encoding='utf-8') as file:
        writer = csv.writer(file, delimiter='\t')
        writer.writerow(['Date', 'Title'])  # Write header
        
        processed_titles = set()  # To avoid duplicates
        
        try:
            # Loop through pages 1 to 49
            for page in range(1, 50):
                url = f"https://money.udn.com/rank/newest/1001/0/{page}"
                driver.get(url)
                
                # Wait for news items to load
                WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.CLASS_NAME, "story__content"))
                )
                
                # Find all news items
                news_items = driver.find_elements(By.CLASS_NAME, "story__content")
                
                for item in news_items:
                    try:
                        # Extract title and date
                        title = item.find_element(By.CLASS_NAME, "story__headline").text.strip()
                        date_text = item.find_element(By.TAG_NAME, "time").text.strip()
                        
                        # Convert date format from "2024-11-03 02:27" to "11/03"
                        date_obj = datetime.strptime(date_text, "%Y-%m-%d %H:%M")
                        date = date_obj.strftime("%Y/%m/%d")
                        
                        # Only process if we haven't seen this title before
                        if title not in processed_titles:
                            processed_titles.add(title)
                            writer.writerow([date, title])
                            print(f"Page {page} - Scraped: {date} - {title}")
                    
                    except Exception as e:
                        print(f"Error processing news item: {e}")
                        continue
                
                # Small delay between pages to be polite to the server
                time.sleep(1)
                
        except Exception as e:
            print(f"An error occurred: {e}")
        
        finally:
            driver.quit()
            print(f"Scraping completed. Total articles: {len(processed_titles)}")

if __name__ == "__main__":
    scrape_news()