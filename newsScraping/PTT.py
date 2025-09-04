import requests
from bs4 import BeautifulSoup
from datetime import datetime
import csv
import time

def get_article_content(article_url):
    """Retrieve the full date and title from the article page."""
    try:
        response = requests.get(f"https://www.ptt.cc{article_url}", cookies={'over18': '1'})
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Extract the title and date from the article's metadata
        meta_values = soup.find_all("span", class_="article-meta-value")
        if len(meta_values) < 4:
            return None, None  # Skip if metadata is incomplete
            
        title = meta_values[2].text.strip()
        date_text = meta_values[3].text.strip()
        
        # Convert the date to YYYY/MM/DD format
        full_date = datetime.strptime(date_text, "%a %b %d %H:%M:%S %Y").strftime("%Y/%m/%d")
        
        return full_date, title
    except Exception as e:
        print(f"Error retrieving article content: {e}")
        return None, None

def scrape_ptt_page(page_number):
    """Scrape a single page of PTT forum for article links and meta info."""
    url = f'https://www.ptt.cc/bbs/Stock/index{page_number}.html'
    try:
        response = requests.get(url, cookies={'over18': '1'})  # Bypass age verification
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        articles = []
        
        # Find all article entries
        entries = soup.find_all("div", class_="r-ent")
        for entry in entries:
            title_element = entry.find("div", class_="title")
            title_text = title_element.text.strip()
            
            # Skip articles with specific titles
            if '(本文已被刪除)' in title_text or '[公告]' in title_text or '盤後閒聊' in title_text:
                continue
            
            # Extract the article URL
            link_element = title_element.find("a")
            if not link_element:
                continue  # Skip if there's no link (deleted post)
                
            article_url = link_element['href']
            
            # Extract the full date and title by visiting the article page
            full_date, title = get_article_content(article_url)
            if full_date and title:
                articles.append([full_date, title])
                
        return articles
    except Exception as e:
        print(f"Error fetching page {page_number}: {e}")
        return []

def scrape_ptt_forum(start_page, end_page):
    """Scrape multiple pages and save to TSV file."""
    try:
        with open('PTT.tsv', 'w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f, delimiter='\t')
            writer.writerow(['Date', 'Title'])
            
            for page in range(start_page, end_page - 1, -1):
                articles = scrape_ptt_page(page)
                
                if articles:
                    for article in articles:
                        writer.writerow(article)
                        print(article)
                    print(f"Successfully wrote {len(articles)} articles from page {page}")
                else:
                    print(f"No articles found on page {page}")
                    
                time.sleep(1)  # Optional delay to reduce load on the server
                
    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    scrape_ptt_forum(8010, 1)  # Adjust page numbers as needed
