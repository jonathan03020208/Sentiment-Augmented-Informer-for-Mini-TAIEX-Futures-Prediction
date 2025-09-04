import os
import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service as ChromeService
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time

# Sentiment mapping
sentiment_mapping = {
    "strong positive": 2,
    "positive": 1.5,
    "moderately positive": 1,
    "mildly positive": 0.5,
    "neutral": 0,
    "mildly negative": -0.5,
    "moderately negative": -1,
    "negative": -1.5,
    "strong negative": -2
}

# Setup the Chrome driver
def setup_driver():
    chrome_options = Options()
    chrome_options.add_argument("--ignore-certificate-errors")
    chrome_options.add_argument("--log-level=3")
    chrome_options.add_argument("--silent")
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--headless')
    chrome_options.add_argument('--disable-dev-shm-usage')
    driver = webdriver.Chrome(service=ChromeService(ChromeDriverManager().install()), options=chrome_options)
    return driver

def get_sentiment(driver, text):
    FinMA_url = "https://e880878c4468810bb6.gradio.live"
    #run FinMA/scripts/run_interface.sh first and change url accordingly
    driver.get(FinMA_url)
    wait = WebDriverWait(driver, 10)
    
    # Input text into the Gradio textbox
    input_box = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "textarea")))
    input_box.clear()
    input_box.send_keys(text)
    
    # Click the Submit button
    submit_button = driver.find_element(By.XPATH, "//button[contains(text(), 'Submit')]")
    submit_button.click()
    
    # Wait for output
    output_box = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "textarea[aria-label='Output']")))
    sentiment = output_box.get_attribute("value").strip()
    
    return sentiment

def process_tsv_files():
    input_folder = "files"
    output_folder = "output_files"
    os.makedirs(output_folder, exist_ok=True)
    
    driver = setup_driver()
    
    for file in os.listdir(input_folder):
        if file.endswith(".tsv"):
            input_path = os.path.join(input_folder, file)
            df = pd.read_csv(input_path, sep='\t')
            
            scores, labels = [], []
            for _, row in df.iterrows():
                text = row['Title']
                sentiment_label = get_sentiment(driver, text)
                sentiment_score = sentiment_mapping.get(sentiment_label, 0)
                
                scores.append(sentiment_score)
                labels.append(sentiment_label)
                time.sleep(1)  # Avoid overwhelming the server
            
            df['Sentiment_score'] = scores
            df['Sentiment_label'] = labels
            
            output_filename = f"{os.path.splitext(file)[0]}_with_sentiment_scores_FinMA.tsv"
            output_path = os.path.join(output_folder, output_filename)
            df.to_csv(output_path, sep='\t', index=False)
    
    driver.quit()

if __name__ == "__main__":
    process_tsv_files()
