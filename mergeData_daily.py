import pandas as pd
import os
from utils.data_loader import load_price_data, load_sentiment_data

def format_data_for_informer(price_data_path, sentiment_paths, output_path):
    # Load original data
    price_data = load_price_data(price_data_path, use_combined=True)
    sentiment_data = load_sentiment_data(sentiment_paths)
    
    # Merge price and sentiment data
    df = pd.merge(
        price_data,
        sentiment_data,
        on='Date',
        how='left'
    )
    
    # Fill missing sentiment values with 0
    sentiment_cols = [col for col in df.columns if 'sentiment_' in col]
    df[sentiment_cols] = df[sentiment_cols].fillna(0)
    
    # Get price columns (including Close but excluding Date)
    price_cols = ['Open', 'High', 'Low', 'Close', 'Volume']
    df['Target'] = df['Close']
    # Reorder columns to match Informer format:
    # [date, price features, sentiment features, target feature]
    df = df[['Date'] + price_cols + sentiment_cols + ['Target']]
    
    # Rename Date to date for consistency with Informer
    df = df.rename(columns={'Date': 'date'})
    
    
    # Save formatted data
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    df.to_csv(output_path, index=False)
    
    print("Column order:")
    print("1. date")
    print("2. Price features:", price_cols)
    print("3. Sentiment features:", sentiment_cols)
    
    return df, price_cols + sentiment_cols

if __name__ == "__main__":
    # Paths
    #price_data_path = "/home/rhome/jonathan0302/financeNewsTest/futurePrices_processed_hourly"
    price_data_path = "C:\\Users\\dcslab\\Desktop\\financeNewsTest\\financeNewsTest\\futurePrices_processed_filtered_time_Cont"
    #sentiment_paths = ['FinGPT_llama_average', 'FinGPT_internlm_average', 'FinMA_average']
    sentiment_paths = ['FinGPT_llama_Cont_average', 'FinGPT_internlm_Cont_average', 'FinMA_Cont_average']
    output_path = "informer_github/Informer2020/data/financial_data_daily_dayOnly_Cont.csv"
    
    # Format and save data
    df, feature_cols = format_data_for_informer(price_data_path, sentiment_paths, output_path)
    print(f"\nData saved to {output_path}")