from selenium import webdriver
from selenium.webdriver.common.by import By
from datetime import datetime
from selenium.webdriver.chrome.service import Service as ChromeService
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options
import csv

def setup_driver():
    chrome_options = Options()
    chrome_options.add_argument("--ignore-certificate-errors")
    chrome_options.add_argument("--log-level=3")
    chrome_options.add_argument("--silent")
    chrome_options.add_argument('--no-sandbox')
    driver = webdriver.Chrome(service=ChromeService(ChromeDriverManager().install()), options=chrome_options)
    return driver

def scrape_news():
    base_url = "https://www.chinatimes.com/money/total?page={}&chdtv"
    
    # Create/open TSV file
    with open('中時新聞網.tsv', 'w', newline='', encoding='utf-8') as file:
        writer = csv.writer(file, delimiter='\t')
        writer.writerow(['Date', 'Title'])  # Write header
        
        processed_titles = set()  # To avoid duplicates
        
        try:
            for page in range(1, 11):  # Loop through pages 1 to 10
                url = base_url.format(page)
                
                # Re-initialize the driver for each page
                driver = setup_driver()
                driver.get(url)
                
                # Find all news items on the page
                news_items = driver.find_elements(By.CSS_SELECTOR, "li .articlebox-compact")
                
                for item in news_items:
                    try:
                        # Extract date and title
                        date_text = item.find_element(By.CSS_SELECTOR, "time .date").text
                        title_element = item.find_element(By.CSS_SELECTOR, "h3.title a")
                        
                        # Format date to YYYY/MM/DD
                        date = datetime.strptime(date_text, "%Y/%m/%d").strftime("%Y/%m/%d")
                        title = title_element.text.strip()
                        
                        # Only process if we haven't seen this title before
                        if title not in processed_titles:
                            processed_titles.add(title)
                            writer.writerow([date, title])
                            print(f"Scraped: {date} - {title}")
                    
                    except Exception as e:
                        print(f"Error processing news item: {e}")
                        continue
                
                # Close the driver after each page
                driver.quit()
        
        except Exception as e:
            print(f"An error occurred: {e}")
        
if __name__ == "__main__":
    scrape_news()
