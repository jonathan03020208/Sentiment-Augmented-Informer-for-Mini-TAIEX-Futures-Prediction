from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service as ChromeService
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
import pandas as pd
import time
from datetime import datetime, timedelta
import re
from tqdm import tqdm

def convert_time(time_string):
    """Convert various time formats to datetime.date"""
    # Check if the time string is a relative time
    relative_match = re.match(r"(\d+)\s*(天|小時|分鐘)前", time_string)
    if relative_match:
        quantity = int(relative_match.group(1))
        unit = relative_match.group(2)
        if unit == '天':
            return (datetime.now() - timedelta(days=quantity)).date()
        elif unit == '小時':
            return (datetime.now() - timedelta(hours=quantity)).date()
        elif unit == '分鐘':
            return (datetime.now() - timedelta(minutes=quantity)).date()
    
    # Check if the time string is an absolute date
    absolute_match = re.match(r"(\d{4})年(\d{1,2})月(\d{1,2})日", time_string)
    if absolute_match:
        year = int(absolute_match.group(1))
        month = int(absolute_match.group(2))
        day = int(absolute_match.group(3))
        return datetime(year, month, day).date()
    
    return None

def scrape_yahoo_finance_url(driver, url):
    """Scrape a specific Yahoo Finance URL"""
    print(f"\nScraping URL: {url}")
    driver.get(url)
    
    # Scroll multiple times to load all content
    num_scrolls = 200  # You can adjust this number
    for _ in tqdm(range(num_scrolls), desc="Scrolling", unit="scroll"):
        driver.execute_script("window.scrollBy(0, 3000);")
        time.sleep(2)
    
    # Find all titles and times using the specific CSS selectors
    titles = driver.find_elements(By.CSS_SELECTOR, "h3[class='Mb(5px)']")
    times = driver.find_elements(By.CSS_SELECTOR, "div[class='C(#959595) Fz(13px) C($c-fuji-grey-f) Fw(n)! Mend(14px)! D(ib) Mb(6px)']")
    
    print(f"Found {len(titles)} titles and {len(times)} time elements")
    
    # Process the data
    data = []
    for title, time_element in zip(titles, times):
        try:
            publisher, relative_time = time_element.text.split(" • ")
            absolute_date = convert_time(relative_time)
            if absolute_date:
                data.append([absolute_date, title.text])
        except Exception as e:
            print(f"Error processing entry: {str(e)}")
            continue
    
    # Create DataFrame
    df = pd.DataFrame(data, columns=['Date', 'Title'])
    
    if not df.empty:
        df = df.sort_values('Date', ascending=False)
        df['Date'] = df['Date'].apply(lambda x: x.strftime('%Y/%m/%d'))
    
    return df

def scrape_all_yahoo_finance():
    # Setup Chrome options
    chrome_options = Options()
    chrome_options.add_argument("--ignore-certificate-errors")
    chrome_options.add_argument("--log-level=3")
    chrome_options.add_argument("--silent")
    chrome_options.add_argument("--timeout=60")
    chrome_options.add_argument('--no-sandbox')
    
    # URLs to scrape
    urls = {
        'reporter': 'https://tw.news.yahoo.com/tw.stock.yahoo.com--finance/archive',
        'editorial': 'https://tw.news.yahoo.com/twfinance_editorial_789--finance/archive'
    }
    
    # Initialize the driver
    driver = webdriver.Chrome(service=ChromeService(ChromeDriverManager().install()), options=chrome_options)
    
    try:
        # Scrape reporter articles
        print("\nScraping reporter articles...")
        df_reporter = scrape_yahoo_finance_url(driver, urls['reporter'])
        print(f"Reporter articles scraped: {len(df_reporter)}")
        
        # Scrape editorial articles
        print("\nScraping editorial articles...")
        df_editorial = scrape_yahoo_finance_url(driver, urls['editorial'])
        print(f"Editorial articles scraped: {len(df_editorial)}")
        
        # Combine both datasets
        df_combined = pd.concat([df_reporter, df_editorial])
        df_combined = df_combined.drop_duplicates().sort_values('Date', ascending=False)
        
        return df_reporter, df_editorial, df_combined
        
    finally:
        driver.quit()

# Run the scraper
if __name__ == "__main__":
    print("Starting to scrape Yahoo Finance News...")
    df_reporter, df_editorial, df_combined = scrape_all_yahoo_finance()
    
    # Save reporter articles
    df_reporter.to_csv('YAHOO財經特派記者.tsv', sep='\t', index=False, encoding='utf-8-sig')
    print(f"\nReporter articles saved: {len(df_reporter)}")
    
    # Save editorial articles
    df_editorial.to_csv('YAHOO奇摩財經編輯室.tsv', sep='\t', index=False, encoding='utf-8-sig')
    print(f"Editorial articles saved: {len(df_editorial)}")
    
    # Save combined articles
    df_combined.to_csv('YAHOO.tsv', sep='\t', index=False, encoding='utf-8-sig')
    print(f"Combined articles saved: {len(df_combined)}")