import os
import pandas as pd

# 定義每個模型資料夾的路徑
#folders = {
#    'FinGPT_llama': r'C:\Users\dcslab\Desktop\financeNewsTest\financeNewsTest\FinGPT_llama',
#    'FinGPT_internlm': r'C:\Users\dcslab\Desktop\financeNewsTest\financeNewsTest\FinGPT_internlm',
#    'FinMA': r'C:\Users\dcslab\Desktop\financeNewsTest\financeNewsTest\FinMA'
#}
folders = {
    'FinGPT_llama': r'C:\Users\dcslab\Desktop\financeNewsTest\financeNewsTest\FinGPT_llama_Cont',
    'FinGPT_internlm': r'C:\Users\dcslab\Desktop\financeNewsTest\financeNewsTest\FinGPT_internlm_Cont',
    'FinMA': r'C:\Users\dcslab\Desktop\financeNewsTest\financeNewsTest\FinMA_Cont'
}

# 初始化結果字典
results = {}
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

# 處理每個模型的資料夾
for model, folder in folders.items():
    model_results = {'file_sentiment_counts': {}, 'total_sentiment_counts': {}}
    
    # 遍歷資料夾中的所有 TSV 檔案
    for filename in os.listdir(folder):
        if filename.endswith('.tsv'):
            file_path = os.path.join(folder, filename)
            try:
                # 讀取 TSV 檔案，並強制轉換情感分數為數值型
                df = pd.read_csv(file_path, sep='\t', header=None, names=['Date', 'News Title', 'Sentiment Score', 'Sentiment Label'], skiprows=1)
                df['Sentiment Score'] = pd.to_numeric(df['Sentiment Score'], errors='coerce')
                
                
                df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
                
                filter_date = pd.to_datetime('2025-07-01')
                df_filtered = df[df['Date'] < filter_date]
                
                nan_rows = df[df['Sentiment Score'].isna()]
                if not nan_rows.empty:
                    print(f"\nFile: {filename} - Found rows with NaN Sentiment Score:")
                    print(nan_rows)
                    
                    # 使用標籤轉換 NaN 分數
                    def convert_score(label):
                    
                        if isinstance(label, str):
                            clean_label = label.strip().lower().replace('<', '').replace('>', '').replace('_', ' ')
                            if label != clean_label:
                                print(label)
                                input()
                            return sentiment_mapping.get(clean_label, 0)
                        return 0

                    df.loc[df['Sentiment Score'].isna(), 'Sentiment Score'] = df.loc[df['Sentiment Score'].isna(), 'Sentiment Label'].apply(convert_score)

                    print("\nAfter conversion based on sentiment labels:")
                    print(df[df.index.isin(nan_rows.index)])
                    input("Press Enter to continue after reviewing corrected rows...")
                
                # 計算每個檔案中每個情感分數的出現次數
                file_score_counts = df['Sentiment Score'].value_counts().to_dict()
                model_results['file_sentiment_counts'][filename] = file_score_counts
                
                # 計算每個模型中所有檔案的情感分數總數
                for score, count in file_score_counts.items():
                    model_results['total_sentiment_counts'][score] = model_results['total_sentiment_counts'].get(score, 0) + count
            
            except Exception as e:
                print(f"Error processing file {filename}: {e}")
    
    # 儲存當前模型的結果
    results[model] = model_results

# 顯示結果
for model, data in results.items():
    print(f"\nModel: {model}")
    
    print("\nSentiment Score Counts by File:")
    for filename, file_counts in data['file_sentiment_counts'].items():
        print(f"  {filename}: {file_counts}, {sum(file_counts.values())}")
    
    print("\nTotal Sentiment Score Counts:")
    
    tmp=0
    for score, count in data['total_sentiment_counts'].items():
        print(f"  {score}: {count}")
        tmp += count
    print(tmp)
