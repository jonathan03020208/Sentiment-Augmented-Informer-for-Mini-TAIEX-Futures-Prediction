from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service as ChromeService
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, ElementClickInterceptedException, NoSuchElementException
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
import time
import csv
import os
import re

def setup_driver():
    """Initialize and return the Chrome WebDriver with specified options"""
    chrome_options = Options()
    chrome_options.add_argument("--ignore-certificate-errors")
    chrome_options.add_argument("--log-level=3")
    chrome_options.add_argument("--silent")
    chrome_options.add_argument('--no-sandbox')
    driver = webdriver.Chrome(service=ChromeService(ChromeDriverManager().install()), options=chrome_options)
    return driver

def wait_for_user_setup(driver, url):
    """Open the webpage and wait for user to complete manual setup"""
    try:
        driver.get(url)
        input("Please complete any necessary manual setup and press Enter to continue...")
    except Exception as e:
        print(f"Error loading page: {e}")
        raise

def parse_date_range(date_range_text):
    """Parse the date range text and return start and end dates"""
    try:
        match = re.search(r'(\d{4}/\d{2}/\d{2}) - (\d{4}/\d{2}/\d{2})', date_range_text)
        if match:
            start_date = datetime.strptime(match.group(1), '%Y/%m/%d')
            end_date = datetime.strptime(match.group(2), '%Y/%m/%d')
            return start_date, end_date
        else:
            return None, None
    except Exception as e:
        print(f"Error parsing date range: {e}")
        return None, None

def wait_for_article_content(driver, timeout=10):
    """Wait for the article content to be fully loaded"""
    try:
        WebDriverWait(driver, timeout).until(
            EC.presence_of_all_elements_located((By.CLASS_NAME, 'c1buaxct'))
        )
        WebDriverWait(driver, timeout).until(
            EC.presence_of_all_elements_located((By.CLASS_NAME, 'n1hj6r9n'))
        )
        WebDriverWait(driver, timeout).until(
            EC.presence_of_all_elements_located((By.CLASS_NAME, 'list-title'))
        )
    except TimeoutException:
        print("Timeout waiting for article content to load.")

'''def scroll_and_load_more(driver, last_count, step_size=500, pause_time=2):
    """Scroll down the page in smaller steps and return True if new articles were loaded."""
    try:
        total_height = driver.execute_script("return document.body.scrollHeight")
        current_position = 0
        
        while current_position < total_height:
            # Scroll down by `step_size` pixels
            driver.execute_script(f"window.scrollBy(0, {step_size});")
            current_position += step_size
            time.sleep(pause_time)  # Wait for content to load incrementally

            # Check if new content is loaded
            current_count = len(driver.find_elements(By.CLASS_NAME, 'c1buaxct'))
            if current_count > last_count:
                return True

            # Update total height in case more content is added
            total_height = driver.execute_script("return document.body.scrollHeight")

        return False
    except Exception as e:
        print(f"Error during incremental scrolling: {e}")
        return False'''
def scroll_and_load_more(driver, last_count, step_size=500, pause_time=1, scrolls_before_check=10):
    """Scroll down the page a specified number of times before checking if new articles were loaded."""
    try:
        for _ in range(scrolls_before_check):
            # Scroll down by `step_size` pixels
            driver.execute_script(f"window.scrollBy(0, {step_size});")
            time.sleep(pause_time)  # Wait for content to load incrementally

        # After scrolling `scrolls_before_check` times, check if new content is loaded
        current_count = len(driver.find_elements(By.CLASS_NAME, 'c1buaxct'))
        if current_count > last_count:
            return True  # New content loaded, return True
        else:
            return False  # No new content loaded
    except Exception as e:
        print(f"Error during incremental scrolling: {e}")
        return False


def scrape_articles(url, output_file):
    """Main function to scrape articles"""
    driver = setup_driver()
    try:
        # Wait for user setup
        wait_for_user_setup(driver, url)
        
        # Get the date range from the page
        date_range_element = driver.find_element(By.CSS_SELECTOR, ".d1qm9hjs")
        start_date, end_date = parse_date_range(date_range_element.text)
        
        # Create/open TSV file in append mode
        with open(output_file, 'a', newline='', encoding='utf-8') as f:
            writer = csv.writer(f, delimiter='\t')
            
            articles_seen = set()  # To track unique articles
            consecutive_no_new = 0  # Counter for consecutive scrolls without new articles
            
            while True:
                try:
                    # Wait until the content is fully loaded
                    wait_for_article_content(driver)
                    
                    # Get current article count
                    current_articles = driver.find_elements(By.CLASS_NAME, 'c1buaxct')
                    current_count = len(current_articles)
                    
                    # Scroll to load more content
                    new_articles_loaded = scroll_and_load_more(driver, current_count)
                    if not new_articles_loaded:
                        consecutive_no_new += 1
                        print(f"No new articles loaded after scroll #{consecutive_no_new}")
                        if consecutive_no_new >= 3:
                            print("No new articles loaded after multiple attempts. Stopping.")
                            break
                        continue
                    
                    # Parse the page content
                    soup = BeautifulSoup(driver.page_source, 'html.parser')
                    articles = soup.find_all('div', class_='c1buaxct')
                    
                    new_articles_found = False
                    for article in articles:
                        try:
                            time_element = article.find('time', class_='n1hj6r9n')
                            title_element = article.find('p', class_='list-title')
                            
                            if time_element and title_element:
                                time_text = time_element.text.strip()
                                title = title_element.find('a').text.strip()
                                
                                # Skip if we've already seen this article
                                if title in articles_seen:
                                    continue
                                    
                                articles_seen.add(title)
                                new_articles_found = True
                                
                                # Adjust the article date based on the date range
                                if start_date and end_date:
                                    article_date = parse_date(time_text, start_date.year)
                                    if article_date and start_date <= datetime.strptime(article_date, '%Y/%m/%d') <= end_date:
                                        writer.writerow([article_date, title])
                                        print(f"Scraped: {article_date} - {title}")
                                    else:
                                        continue
                                else:
                                    article_date = parse_date(time_text, start_date.year)
                                    if article_date:
                                        writer.writerow([article_date, title])
                                        print(f"Scraped: {article_date} - {title}")
                        
                        except Exception as e:
                            print(f"Error processing article: {e}")
                            continue
                    
                    if new_articles_found:
                        consecutive_no_new = 0  # Reset counter when new articles are found
                        
                except TimeoutException:
                    print("Timeout while loading content. Retrying...")
                    continue
                except Exception as e:
                    print(f"Unexpected error: {e}")
                    break
                
        print(f"Scraping completed.")
                
    finally:
        input()
        driver.quit()

def parse_date(time_text, start_year):
    """Parse the date from the time text"""
    try:
        if ':' in time_text:  # Format: HH:MM (today)
            return datetime.now().strftime('%Y/%m/%d')
        else:  # Format: MM-DD (for past articles)
            month, day = map(int, time_text.split('-'))
            # Use start_year directly as the year
            return datetime(start_year, month, day).strftime('%Y/%m/%d')
    except (ValueError, IndexError):
        print(f"Error parsing date {time_text}")
        return None

if __name__ == "__main__":
    url = "https://m.cnyes.com/news/cat/tw_stock"
    output_file = "鉅亨網.tsv"
    with open("鉅亨網.tsv", 'w', encoding='utf-8') as f:
        f.write('Date\tTitle\n')
    while True:
        try:
            scrape_articles(url, output_file)
            break
        except Exception as e:
            print(f"An error occurred: {e}")
            print("Restarting the scraping process from the manual setup.")