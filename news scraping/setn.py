from selenium import webdriver
from selenium.webdriver.common.by import By
from datetime import datetime
from selenium.webdriver.chrome.service import Service as ChromeService
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import csv

def setup_driver():
    chrome_options = Options()
    chrome_options.add_argument("--ignore-certificate-errors")
    chrome_options.add_argument("--log-level=3")
    chrome_options.add_argument("--silent")
    chrome_options.add_argument('--no-sandbox')
    driver = webdriver.Chrome(service=ChromeService(ChromeDriverManager().install()), options=chrome_options)
    return driver

def scroll_page(driver, scroll_pause_time=2):
    """Scroll the page and return True if new content was loaded, False otherwise"""
    last_height = driver.execute_script("return document.body.scrollHeight")
    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
    time.sleep(scroll_pause_time)
    new_height = driver.execute_script("return document.body.scrollHeight")
    return new_height != last_height

def scrape_news():
    driver = setup_driver()
    url = "https://www.setn.com/ViewAll.aspx?PageGroupID=2"
    driver.get(url)
    
    # Create/open TSV file
    with open('三立新聞網.tsv', 'w', newline='', encoding='utf-8') as file:
        writer = csv.writer(file, delimiter='\t')
        writer.writerow(['Date', 'Title'])  # Write header
        
        processed_titles = set()  # To avoid duplicates
        
        try:
            while True:
                # Wait for news items to load
                WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.CLASS_NAME, "newsItems"))
                )
                
                # Find all news items
                news_items = driver.find_elements(By.CLASS_NAME, "newsItems")
                
                for item in news_items:
                    try:
                        # Extract date and title
                        date_text = item.find_element(By.TAG_NAME, "time").text
                        date = date_text.split()[0]  # Get only the date part (11/02)
                        
                        title_element = item.find_element(By.CLASS_NAME, "view-li-title")
                        title = title_element.text.strip()
                        
                        # Only process if we haven't seen this title before
                        if title not in processed_titles:
                            processed_titles.add(title)
                            writer.writerow([date, title])
                            print(f"Scraped: {date} - {title}")
                    
                    except Exception as e:
                        print(f"Error processing news item: {e}")
                        continue
                
                # Try to scroll and load more content
                if not scroll_page(driver):
                    print("Reached end of page or no new content loaded")
                    break
                
        except Exception as e:
            print(f"An error occurred: {e}")
        
        finally:
            driver.quit()

if __name__ == "__main__":
    scrape_news()