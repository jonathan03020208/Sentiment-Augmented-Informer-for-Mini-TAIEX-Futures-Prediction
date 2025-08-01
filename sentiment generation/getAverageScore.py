import pandas as pd
import glob
import os
import sys
import argparse

def process_sentiment_files(folder_path, output_folder):
    """
    Process TSV files containing sentiment data and calculate daily averages.
    
    Parameters:
    folder_path (str): Path to the folder containing TSV files
    
    Returns:
    dict: Dictionary containing DataFrames with daily averages for each file
    """
    # Dictionary to store results for each file
    results = {}
    
    # Get all TSV files in the folder
    tsv_files = glob.glob(os.path.join(folder_path, "*.tsv"))
    #tsv_files = glob.glob(os.path.join(folder_path, "*_future_only.tsv"))
    
    if not tsv_files:
        print(f"No TSV files found in {folder_path}")
        sys.exit(1)
    
    for file_path in tsv_files:
        try:
            # Generate output filename (keeping .tsv extension)
            filename = os.path.basename(file_path)
            output_name = f"daily_avg_{filename}"  # Already has .tsv extension
            output_path = os.path.join(output_folder, output_name)
            
            # Skip if output file already exists
            if os.path.exists(output_path):
                print(f"Skipping {filename} - output already exists: {output_name}")
                continue
            
            # Read TSV file
            df = pd.read_csv(file_path, sep='\t', parse_dates=['Date'])
            
            # Debug: Check for problematic sentiment scores
            problematic_rows = df[pd.to_numeric(df['sentiment_score'], errors='coerce').isna()]
            if not problematic_rows.empty:
                print(f"\nProblematic rows in {filename}:")
                print(problematic_rows[['Date', 'Title', 'sentiment_score']])
                print("\n")
            
            # Calculate daily averages
            daily_avg = df.groupby('Date').agg({
                'sentiment_score': ['mean', 'count']
            })
            
            # Rename columns to be more readable
            daily_avg.columns = ['average_sentiment', 'count']
            daily_avg = daily_avg.round(3)
            
            # Reset index to make Date a column
            daily_avg = daily_avg.reset_index()
            
            # Store results with filename as key
            results[filename] = {
                'data': daily_avg,
                'output_path': output_path
            }
            
            print(f"Processed: {filename}")
            
        except Exception as e:
            print(f"Error processing {file_path}: {str(e)}")
            import traceback
            print(traceback.format_exc())
    
    return results

def save_results(results, output_folder):
    """
    Save the results to separate TSV files.
    
    Parameters:
    results (dict): Dictionary containing DataFrames with daily averages
    output_folder (str): Path to save the output files
    """
    # Create output folder if it doesn't exist
    os.makedirs(output_folder, exist_ok=True)
    
    # Save each result to a separate file
    for filename, result_info in results.items():
        df = result_info['data']
        output_path = result_info['output_path']
        # Save as TSV with index=False to avoid extra column
        df.to_csv(output_path, sep='\t', index=False)
        print(f"Saved daily averages to: {output_path}")

def main():
    # Set up command line argument parsing
    parser = argparse.ArgumentParser(description='Calculate daily sentiment averages from TSV files')
    parser.add_argument('folder_path', help='Path to the folder containing TSV files')
    args = parser.parse_args()
    
    # Validate input folder
    if not os.path.isdir(args.folder_path):
        print(f"Error: {args.folder_path} is not a valid directory")
        sys.exit(1)
    
    # Create output folder path
    output_folder = args.folder_path.rstrip('/') + "_average"
    #output_folder = args.folder_path.rstrip('/') + "_future_average"
    
    # Process the files
    results = process_sentiment_files(args.folder_path, output_folder)
    
    if results:
        # Save results to files
        save_results(results, output_folder)
        print(f"\nProcessing complete. Results saved in: {output_folder}")
    else:
        print("No new files to process.")

if __name__ == "__main__":
    main()