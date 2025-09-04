from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service as ChromeService
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, ElementClickInterceptedException, NoSuchElementException
from datetime import datetime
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

def scroll_page(driver):
    """Scroll to the bottom of the page"""
    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
    time.sleep(2)  # Wait for content to load

def click_load_more(driver):
    """Try to find and click the 'Load More' button"""
    try:
        # Try multiple selectors to find the button
        button = WebDriverWait(driver, 5).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "button.Article-read-more.btn.btn-primary.ga_btn"))
        )
        
        # Check if button is visible
        if not button.is_displayed():
            return False
            
        # Scroll the button into view
        driver.execute_script("arguments[0].scrollIntoView(true);", button)
        time.sleep(1)
        
        # Try to click using JavaScript
        driver.execute_script("arguments[0].click();", button)
        print("Clicked 'Load More' button")
        time.sleep(2)  # Wait for new content to load
        return True
    except Exception as e:
        print(f"Button not found or not clickable: {e}")
        return False

def convert_date(date_str):
    """Convert date from '2024.08.15' to '2024/08/15'"""
    try:
        date_obj = datetime.strptime(date_str, "%Y.%m.%d")
        return date_obj.strftime("%Y/%m/%d")
    except:
        return date_str

def scrape_news():
    driver = setup_driver()
    url = "https://www.businessweekly.com.tw/channel/insight/0000000320"
    driver.get(url)
    
    # Create/open TSV file
    with open('商業週刊.tsv', 'w', newline='', encoding='utf-8') as file:
        writer = csv.writer(file, delimiter='\t')
        writer.writerow(['Date', 'Title'])  # Write header
        
        processed_titles = set()  # To avoid duplicates
        consecutive_no_new_content = 0
        max_no_new_content = 5  # Stop if we don't find new content after 5 attempts
        scroll_count = 0
        
        try:
            while consecutive_no_new_content < max_no_new_content:
                # Find all articles currently loaded
                articles = driver.find_elements(By.CLASS_NAME, "Article-img-caption")
                
                # Process visible articles
                new_articles_found = False
                for article in articles:
                    try:
                        # Extract title and date
                        title_element = article.find_element(By.CSS_SELECTOR, ".Article-content a")
                        title = title_element.text.strip()
                        
                        date_element = article.find_element(By.CLASS_NAME, "Article-date")
                        date = convert_date(date_element.text.strip())
                        
                        # Only process if we haven't seen this title before
                        if title not in processed_titles:
                            processed_titles.add(title)
                            writer.writerow([date, title])
                            print(f"Scraped: {date} - {title}")
                            new_articles_found = True
                    
                    except Exception as e:
                        print(f"Error processing article: {e}")
                        continue
                
                # Scroll and increment counter
                scroll_page(driver)
                scroll_count += 1
                
                # Try to click the "Load More" button every 3 scrolls
                if scroll_count % 3 == 0:
                    if click_load_more(driver):
                        consecutive_no_new_content = 0  # Reset counter if we successfully clicked
                    elif not new_articles_found:
                        consecutive_no_new_content += 1
                        print(f"No new content found. Attempt {consecutive_no_new_content}/{max_no_new_content}")
                elif new_articles_found:
                    consecutive_no_new_content = 0  # Reset counter if we found new articles
                
                time.sleep(2)  # Brief pause between iterations
                
        except Exception as e:
            print(f"An error occurred: {e}")
        
        finally:
            input("waiting")
            driver.quit()
            print(f"Scraping completed. Total articles: {len(processed_titles)}")

if __name__ == "__main__":
    scrape_news()