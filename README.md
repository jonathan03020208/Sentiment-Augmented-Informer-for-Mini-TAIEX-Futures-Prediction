# Sentiment-Augmented-Informer-for-Mini-TAIEX-Futures-Prediction


## 🛠️ System Components

### 1. News Scraping (`newsScraping/`)
- **Purpose**: Collect financial news from multiple Taiwanese news sources
- **Sources**: Business Weekly, China Times, CNYes, CommonWealth, EBC, LTN, PTS, PTT, SETN, Storm, TTV, TVBS, UDN Money, Yahoo Finance
- **Output**: Structured news data with timestamps and content
- **Attention:** These codes need to be run on a pc with Selenium. Can't be run on server.

### 2. Sentiment Analysis (`sentimentGeneration/`)
- **FinMA**: First financial sentiment analysis model, also needs to be run on a pc with Selenium and cannot be run on server.
- **PIXIU**: Advanced financial sentiment analysis framework, two models are used in this framework.
  - **InternLM**: Second financial sentiment analysis model
  - **LLaMA**: Meta's language model for sentiment analysis
- **Output**: Sentiment scores and labels for news articles

### 3. Price Prediction (`informer_github/`)
- **Model**: Informer (Informer: Beyond Efficient Transformer for Long Sequence Time-Series Forecasting)
- **Purpose**: Predict future financial prices using historical data and sentiment features

### 4. Trading Strategy Backtesting (`backtesting/`)
- **Dual Thrust Strategy**: Momentum-based trading strategy
- **Strategy proposed in thesis**: Daily all-in simple strategy.

## 📋 Prerequisites

### Python Dependencies
All required dependencies are listed in `requirements.txt`.


## 🚀 Installation

1. **Install dependencies**:
```bash
# Install all dependencies from main requirements file
pip install -r requirements.txt
```

2. **Prepare data**:
   - Place your financial data in the appropriate directories
   - Ensure data follows the expected format (Date, Open, High, Low, Close, Volume)
   - Change the values of data_parser in run_informer.py accordingly if the columns are different.


## 📊 Usage Examples

### 1. Running Price Prediction
```bash
#Parameters can be changed for custom settings
python informer_github/Informer2020/run_informer.py \
  --model informer \
  --data_path DWT_dayOnly.csv \
  --scale \
  --target Target \
  --des "Testing Description" \
  --train_epochs 20 \
  --batch_size 1 \
  --seq_len 10 \
  --label_len 5 \
  --loss mse \
  --scaler_type minmax
```

### 2. Validating Model Performance and Running Backtesting
- Paths needs to be modified accordingly.
```bash
# Evaluate model performance
	python calculateLoss.py

# Run Dual Thrust strategy backtest
python backtesting/backtest_dualThrust.py

# Run proposed trading strategy backtest
python backtesting/backtest_strategies.py
```



## 📈 Model Parameters

### Informer Model Configuration
- **Sequence Length** (`--seq_len`): Input sequence length for encoder(default: 10)
- **Label Length** (`--label_len`): Input sequence length for decoder (default: 5)
- **Prediction Length** (`--pred_len`): Prediction sequence length (default: 1)

### Training Parameters
- **Epochs** (`--train_epochs`): Training epochs (default: 50)
- **Batch Size** (`--batch_size`): Batch size (default: 1)
- **Learning Rate** (`--learning_rate`): Learning rate (default: 1e-4)
- **Loss Function** (`--loss`): Loss function (default: mse)
- **Scaler Type** (`--scaler_type`): Data normalization (standard/minmax/doubleminmax)

## 📊 Output and Results

### Model Predictions
- **Predictions**: Saved as `.npy` files
- **Metrics**: MSE, RMSE, MAE, MAPE, Directional Accuracy
- **Visualizations**: Price charts with predictions

### Backtesting Results
- **Performance Metrics**: Total return, Sharpe ratio, max drawdown
- **Trade Analysis**: Win rate, total trades, profit/loss
- **Equity Curve**: Portfolio value over time
- **Charts**: Price action with buy/sell signals

## 🔧 Configuration

### Data Format
Your input data should be in CSV format with the following columns:
- `date`: Date column (YYYY-MM-DD format)
- `Open`, `High`, `Low`, `Close`: Price data
- `Volume`: Trading volume
- `Target`: Target variable (usually Close price)
- `sentiment_*`: Sentiment features from news analysis

**Attention:** The code shifts `Target` by one day automatically. Change it in  the data_loader.py in `informer_github/Informer2020` if the target of your data is already matched.



## 🙏 Acknowledgments

- **Informer**: [Informer: Beyond Efficient Transformer for Long Sequence Time-Series Forecasting](https://github.com/zhouhaoyi/Informer2020)
- **PIXIU**: [PIXIU: A Large Language Model, Instruction Data and Evaluation Benchmark for Finance](https://github.com/The-FinAI/PIXIU#)


