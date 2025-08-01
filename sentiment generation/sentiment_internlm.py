import os
import glob
import pandas as pd
import torch
from tqdm import tqdm
from transformers import AutoModel, AutoTokenizer, AutoModelForCausalLM, LlamaForCausalLM, LlamaTokenizerFast, BitsAndBytesConfig
from peft import PeftModel
import gc

def setup_model(base_model, peft_model):
    """Initialize model with proper memory settings"""
    torch.cuda.empty_cache()
    torch.backends.cudnn.benchmark = True
    
    tokenizer = AutoTokenizer.from_pretrained(
        base_model, 
        trust_remote_code=True
    )
    tokenizer.pad_token = tokenizer.eos_token
    
    bnb_config = BitsAndBytesConfig(load_in_8bit=True, llm_int8_enable_fp32_cpu_offload=True)
    model = AutoModelForCausalLM.from_pretrained(
        base_model,
        trust_remote_code=True,
        #device_map="auto",
        #load_in_8bit=True,
        quantization_config=bnb_config,
        device_map="cuda:0",
        torch_dtype=torch.float16
    )
    
    model = PeftModel.from_pretrained(model, peft_model)
    model.eval()
    return model, tokenizer

def get_sentiment_scores(texts, model, tokenizer, sentiment_mapping):
    """Process sentiments with memory management"""
    scores = []
    labels = []
    
    with torch.no_grad():
        for text in texts:
            prompt = f"Instruction: What is the sentiment of this news on the stock market index? Please choose an answer from {{strong positive, positive, moderately positive, mildly positive, neutral, mildly negative, moderately negative, negative, strong negative}}\nInput: {text}\nAnswer: "
            
            tokens = tokenizer(
                prompt, 
                return_tensors='pt',
                truncation=True,
                max_length=512
            ).to(model.device)
            
            res = model.generate(
                **tokens,
                max_length=512,
                pad_token_id=tokenizer.eos_token_id,
                num_return_sequences=1
            )
            
            response_text = tokenizer.decode(res[0], skip_special_tokens=True)
            
            if "Answer:" in response_text:
                sentiment = response_text.split("Answer: ")[1].strip().lower().replace(",", "").replace("{", "").replace("}", "")
                score = sentiment_mapping.get(sentiment, None)
                labels.append(sentiment)  # Append the sentiment label (e.g., "positive")

            else:
                print(f"Unexpected format: {response_text}")
                score = -999
                labels.append(None)
                
            scores.append(score)
            
            torch.cuda.empty_cache()
            del tokens, res
            gc.collect()
            
    return scores, labels  # Now return both scores and labels

def process_file(input_file, model, tokenizer, sentiment_mapping, batch_size=4):
    """Process a single TSV file and add sentiment score per news"""
    print(f"Processing {input_file}")
    
    data = pd.read_csv(input_file, sep='\t', names=['date', 'Title'], skiprows=1)
    data['date'] = pd.to_datetime(data['date'], errors='coerce')
    #data = data[data['date'] >= '2020-01-01'] # Original Scrape
    data = data[data['date'] >= '2024-11-12'] # Second Scrape
    
    if data.empty:
        print(f"No data after 2019 in {input_file}")
        return

    base_name = os.path.splitext(os.path.basename(input_file))[0]
    
    sentiment_scores = []
    sentiment_labels = []  # List to hold sentiment labels
    for i in tqdm(range(0, len(data), batch_size), desc="Processing batches"):
        batch_texts = data['Title'][i:i + batch_size].tolist()
        batch_scores, batch_labels = get_sentiment_scores(batch_texts, model, tokenizer, sentiment_mapping)
        sentiment_scores.extend(batch_scores)
        sentiment_labels.extend(batch_labels)  # Collect sentiment labels
        
        gc.collect()
        torch.cuda.empty_cache()
    
    data['sentiment_score'] = sentiment_scores
    data['sentiment_label'] = sentiment_labels  # Add sentiment label as a new column
    
    folder_name = "FinGPT_internlm"
    os.makedirs(folder_name, exist_ok=True)

    output_file = os.path.join(folder_name, f"{base_name}_with_sentiment_scores_intern.tsv")
    data.to_csv(output_file, sep='\t', index=False)
    print(f"Saved results to {output_file}")

def main():
    input_folder = "filesCont/"
    base_model = "internlm/internlm-20b"
    peft_model = "FinGPT/fingpt-sentiment_internlm-20b_lora"
    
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
    
    model, tokenizer = setup_model(base_model, peft_model)
    
    tsv_files = glob.glob(os.path.join(input_folder, "*.tsv"))
    for input_file in tsv_files:
        process_file(input_file, model, tokenizer, sentiment_mapping)
        torch.cuda.empty_cache()
        gc.collect()

if __name__ == "__main__":
    main()
