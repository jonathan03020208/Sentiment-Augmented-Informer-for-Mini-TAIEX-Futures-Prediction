import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from utils.tools import MinMaxScaler
from datetime import datetime

# Constants
PRICE_MOVEMENT_THRESHOLD = 0.005  # 0.5% threshold
INITIAL_CAPITAL = 1000000  # 1 million initial capital
BASE_FEE = 17.5  # Base transaction fee
VARIABLE_FEE_RATE = 0.00002  # 0.002% of trading price

# Load and unstandardize predictions
def load_predictions(pred_file):
    predictions = np.load(pred_file)
    # Flatten predictions if they're not already 1D
    predictions = predictions.flatten()
    scaler = MinMaxScaler()
    scaler.load_params('data/financial_data_daily_close_dayOnly_scaler_params_minmax.npz')
    return scaler.inverse_transform(predictions)

# Load historical data
def load_historical_data(data_file):
    df = pd.read_csv(data_file)
    df['date'] = pd.to_datetime(df['Date'])  # Convert 'Date' column to datetime
    return df

# Align predictions with historical data
def align_data(df, predictions):
    # Create a DataFrame for strategy
    strategy_df = pd.DataFrame()
    strategy_df['date'] = df['date']
    strategy_df['open'] = df['Open']
    strategy_df['close'] = df['Close']
    
    # Align predictions: first prediction is for the second day
    # Each prediction uses the previous day's data to predict the next day's price
    strategy_df['predicted_close'] = np.nan
    strategy_df.loc[1:, 'predicted_close'] = predictions[:-1]  # Use all predictions except the last one
    
    # Drop the first row since we don't have a prediction for it
    strategy_df = strategy_df.iloc[1:].reset_index(drop=True)
    
    return strategy_df

# Calculate transaction fee
def calculate_fee(price):
    return BASE_FEE + VARIABLE_FEE_RATE * price

# Calculate strategy returns
def calculate_returns(strategy_df):
    # Calculate predicted price movement percentage
    strategy_df['predicted_movement'] = (strategy_df['predicted_close'] - strategy_df['open']) / strategy_df['open']
    
    # Create trading signal based on threshold
    strategy_df['trade_signal'] = np.where(abs(strategy_df['predicted_movement']) > PRICE_MOVEMENT_THRESHOLD, 1, 0)
    
    # Calculate daily returns for different strategies
    # Long-Short Strategy
    strategy_df['ls_position'] = np.where(
        (strategy_df['predicted_close'] > strategy_df['open']) & (strategy_df['trade_signal'] == 1), 1,
        np.where(
            (strategy_df['predicted_close'] < strategy_df['open']) & (strategy_df['trade_signal'] == 1), -1,
            0
        )
    )
    
    # Calculate returns including transaction fees
    strategy_df['ls_fee'] = strategy_df.apply(lambda x: calculate_fee(x['open']) if x['ls_position'] != 0 else 0, axis=1)
    strategy_df['ls_return'] = strategy_df['ls_position'] * (
        (strategy_df['close'] - strategy_df['open']) / strategy_df['open']
    ) - strategy_df['ls_fee'] / INITIAL_CAPITAL
    
    # Long-Only Strategy
    strategy_df['long_position'] = np.where(
        (strategy_df['predicted_close'] > strategy_df['open']) & (strategy_df['trade_signal'] == 1), 1, 0
    )
    strategy_df['long_fee'] = strategy_df.apply(lambda x: calculate_fee(x['open']) if x['long_position'] != 0 else 0, axis=1)
    strategy_df['long_return'] = strategy_df['long_position'] * (
        (strategy_df['close'] - strategy_df['open']) / strategy_df['open']
    ) - strategy_df['long_fee'] / INITIAL_CAPITAL
    
    # Short-Only Strategy
    strategy_df['short_position'] = np.where(
        (strategy_df['predicted_close'] < strategy_df['open']) & (strategy_df['trade_signal'] == 1), -1, 0
    )
    strategy_df['short_fee'] = strategy_df.apply(lambda x: calculate_fee(x['open']) if x['short_position'] != 0 else 0, axis=1)
    strategy_df['short_return'] = strategy_df['short_position'] * (
        (strategy_df['close'] - strategy_df['open']) / strategy_df['open']
    ) - strategy_df['short_fee'] / INITIAL_CAPITAL
    
    # Buy and Hold Strategy (Benchmark)
    strategy_df['bh_return'] = (strategy_df['close'] - strategy_df['open']) / strategy_df['open']
    
    # Calculate cumulative returns for each strategy
    strategy_df['ls_cumulative'] = (1 + strategy_df['ls_return']).cumprod() - 1
    strategy_df['long_cumulative'] = (1 + strategy_df['long_return']).cumprod() - 1
    strategy_df['short_cumulative'] = (1 + strategy_df['short_return']).cumprod() - 1
    strategy_df['bh_cumulative'] = (1 + strategy_df['bh_return']).cumprod() - 1
    
    # Calculate portfolio value
    strategy_df['ls_portfolio'] = INITIAL_CAPITAL * (1 + strategy_df['ls_cumulative'])
    strategy_df['long_portfolio'] = INITIAL_CAPITAL * (1 + strategy_df['long_cumulative'])
    strategy_df['short_portfolio'] = INITIAL_CAPITAL * (1 + strategy_df['short_cumulative'])
    strategy_df['bh_portfolio'] = INITIAL_CAPITAL * (1 + strategy_df['bh_cumulative'])
    
    return strategy_df

# Calculate performance metrics
def calculate_metrics(strategy_df):
    metrics = {}
    
    for strategy in ['ls', 'long', 'short', 'bh']:
        # Total return
        total_return = strategy_df[f'{strategy}_cumulative'].iloc[-1]
        
        # Monthly returns
        monthly_returns = strategy_df.groupby(strategy_df['date'].dt.to_period('M'))[f'{strategy}_return'].apply(lambda x: (1 + x).prod() - 1)
        
        # Sharpe ratio (assuming risk-free rate = 0 for simplicity)
        sharpe_ratio = np.sqrt(252) * strategy_df[f'{strategy}_return'].mean() / strategy_df[f'{strategy}_return'].std()
        
        # Win rate
        win_rate = (strategy_df[f'{strategy}_return'] > 0).mean()
        
        # Number of trades and average trade return
        if strategy == 'bh':
            # Buy & Hold is always in the market
            num_trades = len(strategy_df)
            avg_trade_return = strategy_df[f'{strategy}_return'].mean()
            total_fees = 0
        else:
            num_trades = (strategy_df[f'{strategy}_position'] != 0).sum()
            avg_trade_return = strategy_df[strategy_df[f'{strategy}_position'] != 0][f'{strategy}_return'].mean()
            total_fees = strategy_df[f'{strategy}_fee'].sum()
        
        # Maximum drawdown
        portfolio_values = strategy_df[f'{strategy}_portfolio']
        rolling_max = portfolio_values.expanding().max()
        drawdowns = (portfolio_values - rolling_max) / rolling_max
        max_drawdown = drawdowns.min()
        
        metrics[strategy] = {
            'total_return': total_return,
            'monthly_returns': monthly_returns,
            'sharpe_ratio': sharpe_ratio,
            'win_rate': win_rate,
            'num_trades': num_trades,
            'avg_trade_return': avg_trade_return,
            'total_fees': total_fees,
            'max_drawdown': max_drawdown,
            'final_portfolio_value': portfolio_values.iloc[-1]
        }
    
    return metrics

# Create visualizations
def create_visualizations(strategy_df, metrics):
    # Create figure with subplots
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(15, 12))
    
    # Plot portfolio values for all strategies
    strategies = {
        'Long-Short': ('ls_portfolio', 'b-'),
        'Long-Only': ('long_portfolio', 'g-'),
        'Short-Only': ('short_portfolio', 'r-'),
        'Buy & Hold': ('bh_portfolio', 'k--')
    }
    
    for label, (col, style) in strategies.items():
        ax1.plot(strategy_df['date'], strategy_df[col], style, linewidth=2, label=label)
    
    ax1.set_title('Portfolio Value Over Time', fontsize=12, pad=15)
    ax1.set_xlabel('Date', fontsize=10)
    ax1.set_ylabel('Portfolio Value ($)', fontsize=10)
    ax1.grid(True, linestyle='--', alpha=0.7)
    ax1.legend()
    
    # Plot monthly returns comparison
    monthly_data = pd.DataFrame()
    strategy_labels = ['Long-Short', 'Long-Only', 'Short-Only', 'Buy & Hold']
    strategy_cols = ['ls', 'long', 'short', 'bh']
    
    for strategy in strategy_cols:
        monthly_data[strategy] = metrics[strategy]['monthly_returns']
    
    x = np.arange(len(monthly_data))
    width = 0.2
    
    for i, (label, col) in enumerate(zip(strategy_labels, strategy_cols)):
        ax2.bar(x + i*width, monthly_data[col] * 100, width, label=label)
    
    ax2.set_title('Monthly Returns Comparison (%)', fontsize=12, pad=15)
    ax2.set_xlabel('Month', fontsize=10)
    ax2.set_ylabel('Return (%)', fontsize=10)
    ax2.set_xticks(x + width*1.5)
    ax2.set_xticklabels([str(x) for x in monthly_data.index], rotation=45)
    ax2.grid(True, linestyle='--', alpha=0.7)
    ax2.legend()
    
    plt.tight_layout()
    plt.savefig('strategy_performance.png', dpi=300, bbox_inches='tight')
    plt.close()

def main():
    # Load data
    predictions = load_predictions('real_prediction_37.npy')
    df = load_historical_data('price_data_2024.csv')
    
    # Align data
    strategy_df = align_data(df, predictions)
    
    # Calculate returns
    strategy_df = calculate_returns(strategy_df)
    
    # Calculate metrics
    metrics = calculate_metrics(strategy_df)
    
    # Print metrics
    print("\nStrategy Performance Metrics:")
    for strategy, label in [('ls', 'Long-Short'), ('long', 'Long-Only'), 
                          ('short', 'Short-Only'), ('bh', 'Buy & Hold')]:
        print(f"\n{label} Strategy:")
        print(f"Initial Capital: ${INITIAL_CAPITAL:,.2f}")
        print(f"Final Portfolio Value: ${metrics[strategy]['final_portfolio_value']:,.2f}")
        print(f"Total Return: {metrics[strategy]['total_return']:.2%}")
        print(f"Sharpe Ratio: {metrics[strategy]['sharpe_ratio']:.2f}")
        print(f"Win Rate: {metrics[strategy]['win_rate']:.2%}")
        print(f"Number of Trades: {metrics[strategy]['num_trades']}")
        print(f"Total Transaction Fees: ${metrics[strategy]['total_fees']:,.2f}")
        print(f"Average Trade Return: {metrics[strategy]['avg_trade_return']:.2%}")
        print(f"Maximum Drawdown: {metrics[strategy]['max_drawdown']:.2%}")
        print("\nMonthly Returns:")
        for month, ret in metrics[strategy]['monthly_returns'].items():
            print(f"{month}: {ret:.2%}")
    
    # Create visualizations
    create_visualizations(strategy_df, metrics)
    
    # Save results to CSV
    strategy_df.to_csv('strategy_results.csv', index=False)

if __name__ == "__main__":
    main() 