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

def scrape_pts_news():
    # Setup Chrome options
    chrome_options = Options()
    chrome_options.add_argument("--ignore-certificate-errors")
    chrome_options.add_argument("--log-level=3")
    chrome_options.add_argument("--silent")
    chrome_options.add_argument('--no-sandbox')
    
    # Initialize lists to store data
    titles = []
    dates = []
    
    # Initialize the driver
    driver = webdriver.Chrome(service=ChromeService(ChromeDriverManager().install()), options=chrome_options)
    
    try:
        # Loop through pages 1 to 100
        for page in range(1, 101):
            url = f"https://news.pts.org.tw/category/10?page={page}"
            driver.get(url)
            
            # Wait for the page to load
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.CLASS_NAME, "news-info"))
            )
            
            # Extract breaking news if present
            breaking_news = driver.find_elements(By.CLASS_NAME, "breakingnews")
            for news in breaking_news:
                try:
                    title = news.find_element(By.TAG_NAME, "h2").text.strip()
                    date = news.find_element(By.TAG_NAME, "time").text.strip()
                    #date = date.split()[0]  # Get only the MM/DD part
                    
                    titles.append(title)
                    dates.append(date)
                except:
                    continue
            
            # Extract regular news
            regular_news = driver.find_elements(By.CSS_SELECTOR, "li.d-flex")
            for news in regular_news:
                try:
                    title = news.find_element(By.TAG_NAME, "h2").text.strip()
                    date = news.find_element(By.TAG_NAME, "time").text.strip()
                    date = date.split()[0]  # Get only the MM/DD part
                    
                    titles.append(title)
                    dates.append(date)
                except:
                    continue
            
            # Print progress
            print(f"Completed page {page}/100")
            
            # Small delay to be nice to the server
            time.sleep(1)
            
    except Exception as e:
        print(f"Error occurred: {str(e)}")
    finally:
        driver.quit()
    
    # Create DataFrame
    df = pd.DataFrame({
        'Date': dates,
        'Title': titles
    })
    
    return df

# Run the scraper
if __name__ == "__main__":
    print("Starting to scrape PTS News...")
    df = scrape_pts_news()
    print(f"\nTotal articles scraped: {len(df)}")
    print("\nFirst few articles:")
    print(df.head())
    
    # Save to TSV with Chinese filename and proper encoding
    df.to_csv('公視新聞.tsv', sep='\t', index=False, encoding='utf-8-sig')
    print("\nData saved to '公視新聞.tsv'")