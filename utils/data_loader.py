import pandas as pd
import glob
import os

def load_price_data(price_folder, use_combined=True, file = "combined_daily_data.csv"):
    """Load price data either from combined file or yearly files"""
    if use_combined:
        df = pd.read_csv(os.path.join(price_folder, file))
        print(df.head())
        print(df['Date'])
        input()
        df['Date'] = pd.to_datetime(df['Date'])
        
        # Rename columns to English for consistency
        #df = df.rename(columns={
        #    '日期': 'Date',
        #    '開': 'Open',
        #    '高': 'High',
        #    '低': 'Low',
        #    '收': 'Close',
        #    '成交量': 'Volume',
        #    '成交額': 'Amount'
        #})
        return df
    else:
        # Load yearly files from 2020-2024
        yearly_dfs = []
        for year in range(2020, 2025):
            file_path = os.path.join(price_folder, f"tse-tsea-{year}.csv")
            if os.path.exists(file_path):
                df = pd.read_csv(file_path)
                df['時間'] = pd.to_datetime(df['時間'])
                
                # Rename columns to English
                #df = df.rename(columns={
                #    '時間': 'Date',
                #    '開': 'Open',
                #    '高': 'High',
                #    '低': 'Low',
                #    '收': 'Close',
                #    '成交量': 'Volume',
                #    '成交額': 'Amount'
                #})
                yearly_dfs.append(df)
        
        return pd.concat(yearly_dfs).sort_values('Date')

def load_sentiment_data(sentiment_folders):
    """Load and combine sentiment data from multiple sources and models"""
    combined_sentiments = None
    
    for folder in sentiment_folders:
        folder_sentiments = []
        #model_name = 'llama' if 'llama' in folder else 'intern'
        model_name = os.path.basename(folder).split('_')[0] if len(os.path.basename(folder).split('_'))<3 else os.path.basename(folder).split('_')[1]
        sentiment_files = glob.glob(os.path.join(folder, "*.tsv"))
        #sentiment_files = glob.glob(os.path.join(folder, "*_future_only.tsv"))
        for file in sentiment_files:
            df = pd.read_csv(file, sep='\t')
            df['Date'] = pd.to_datetime(df['Date'])
            source_name = os.path.basename(file).split('_')[2]  # Extract source name
            
            # Create unique column names for each source and model combination
            df = df.rename(columns={
                'average_sentiment': f'sentiment_{source_name}_{model_name}',
                'count': f'count_{source_name}_{model_name}'
            })
            
            # Keep only Date and the renamed sentiment columns
            df = df[['Date', f'sentiment_{source_name}_{model_name}', f'count_{source_name}_{model_name}']]
            folder_sentiments.append(df)
        
        # Merge all files within this folder first
        if folder_sentiments:
            folder_df = folder_sentiments[0]
            for df in folder_sentiments[1:]:
                folder_df = pd.merge(folder_df, df, on='Date', how='outer')
            
            # Merge with the combined results
            if combined_sentiments is None:
                combined_sentiments = folder_df
            else:
                combined_sentiments = pd.merge(combined_sentiments, folder_df, on='Date', how='outer')
    
    return combined_sentiments