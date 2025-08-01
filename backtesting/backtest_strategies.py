'''import numpy as np
import pandas as pd
from backtesting import Backtest, Strategy
from tools import MinMaxScaler, DoubleMinMaxScaler
import matplotlib.pyplot as plt

# 1) Load data & predictions, then scale to TWD notional (50 NTD per point)
def load_data(pred_file, scaler_file, price_csv, scale_type):
    # Load and inverse‐transform your .npy predictions (in index points)
    arr    = np.load(pred_file).flatten()
    scaler = MinMaxScaler() if scale_type == 'MinMax' else DoubleMinMaxScaler()
    scaler.load_params(scaler_file)
    preds  = scaler.inverse_transform(arr)
    
    # Read price data (in index points)
    df = pd.read_csv(price_csv, parse_dates=['Date'])
    df = df.rename(columns={'Date':'Date', 'Open':'Open', 'Close':'Close'})
    
    # Align predictions
    df = df.iloc[1:].copy().reset_index(drop=True)
    df['PredictedClose'] = preds[:len(df)]
    
    # **Scale everything to TWD notional**: 50 NTD per index‐point
    for col in ('Open','Close','PredictedClose'):
        df[col] = df[col] * 50

    # Set DateTimeIndex
    df = df.set_index('Date')
    return df

# 2) Define MTX trading logic
class MTXStrategy(Strategy):
    """
    - Long if predicted close ≥ Open×(1+0.5%)
    - Short if predicted close ≤ Open×(1-0.5%)
    - Close at next bar’s open (trade_on_close=False)
    """
    threshold = 0.005   # 0.5%
    mode      = 'both'  # 'both','long','short'
    day_trade_deposit = 44_750
    
    def init(self):
        self.pred = self.data.PredictedClose

    def next(self):
        price_open = self.data.Open[-1]
        pred_close = self.pred[-1]
        
        # close any existing
        if self.position:
            self.position.close()

        # signals
        go_long  = pred_close >= price_open * (1 + self.threshold)
        go_short = pred_close <= price_open * (1 - self.threshold)
        
        if self.mode in ('both','long') and go_long:
            self.buy()
        elif self.mode in ('both','short') and go_short:
            self.sell()


if __name__ == "__main__":
    df = load_data(
        pred_file = 'real_prediction_37.npy',
        #pred_file = 'real_prediction_51.npy', #doubleMinMax
        scaler_file = 'financial_data_daily_close_dayOnly_scaler_params_minmax.npz',
        #scaler_file = 'financial_data_daily_close_dayOnly_scaler_params_doubleminmax.npz', #doubleMinMax
        price_csv = 'price_data_2024.csv',
        scale_type = 'MinMax'
        #scale_type = 'DoubleMinMax'
    )

    # 3) Run backtests with fixed 44 750 NTD margin per contract
    #    margin fraction = 44 750 / (Open_price × 1 contract)
    initial_price = df['Open'].iloc[0]
    margin_frac   = max(23_000 / initial_price, 1/5)

    results = {}
    for label, mode in [
        ('Both',     'both'),
        ('Long-only','long'),
        ('Short-only','short')
    ]:
        MTXStrategy.mode = mode
        bt = Backtest(
            df,
            MTXStrategy,
            cash       = 1_000_000,
            commission = lambda p, q: 17.5 + abs(p*q)*0.00002,
            trade_on_close=False,
            margin     = margin_frac
        )
        stats = bt.run()
        eq = stats._equity_curve
        eq['Daily PnL'] = eq['Equity'].diff()
        print(eq[['Equity','Daily PnL']].head(5))
        input()
        results[label] = stats
        print(f"\n=== {label} Strategy ===")
        print(stats.to_string())

    # 4) Plot equity curves
    plt.figure(figsize=(14,7))
    for label, stats in results.items():
        eq = stats._equity_curve
        # index is Date, column is 'Equity'
        plt.plot(eq.index, eq['Equity'], label=label)
    plt.title('Equity Curves (TWD Notional)')  
    plt.xlabel('Date')
    plt.ylabel('Equity (NTD)')
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.show()'''
    
    
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from backtesting import Backtest, Strategy
from tools import MinMaxScaler, DoubleMinMaxScaler
import backtrader as bt

# 1) Load data & predictions, then scale to TWD notional (50 NTD per point)
def load_data(pred_file, scaler_file, price_csv, scale_type):
    arr = np.load(pred_file).flatten()
    scaler = MinMaxScaler() if scale_type == 'MinMax' else DoubleMinMaxScaler()
    scaler.load_params(scaler_file)
    preds = scaler.inverse_transform(arr)

    df = pd.read_csv(price_csv, parse_dates=['Date'])
    df = df.rename(columns={'Date': 'Date', 'Open': 'Open', 'Close': 'Close'})
    #df = df.iloc[1:].copy().reset_index(drop=True)
    df = df.iloc[1:len(preds)].reset_index(drop=True)
    df['PredictedClose'] = preds[:len(df)]

    for col in ('Open', 'Close', 'PredictedClose'):
        df[col] = df[col] * 50

    df = df.set_index('Date')
    return df

# 2) MTX Strategy
class MTXStrategy(Strategy):
    threshold = 0.005
    mode = 'both'
    day_trade_deposit = 44_750

    def init(self):
        self.pred = self.data.PredictedClose

    def next(self):
        price_open = self.data.Open[-1]
        pred_close = self.pred[-1]

        if self.position:
            self.position.close()

        go_long = pred_close >= price_open * (1 + self.threshold)
        go_short = pred_close <= price_open * (1 - self.threshold)

        if self.mode in ('both', 'long') and go_long:
            self.buy()
        elif self.mode in ('both', 'short') and go_short:
            self.sell()

# 3) Dual Thrust backtrader Strategy
class DualThrustStrategy(bt.Strategy):
    params = (
        ('k1', 0.14),
        ('k2', 0.2),
        ('n', 1),
    )

    def __init__(self):
        self.order = None
        self.buy_price = None
        self.win_count = 0
        self.total_trades = 0

    def next(self):
        if len(self.data) <= self.params.n:
            return

        highs = [self.data.high[-i] for i in range(1, self.params.n + 1)]
        lows = [self.data.low[-i] for i in range(1, self.params.n + 1)]
        closes = [self.data.close[-i] for i in range(1, self.params.n + 1)]

        HH = max(highs)
        LL = min(lows)
        HC = max(closes)
        LC = min(closes)

        range_ = max(HH - LC, HC - LL)
        open_today = self.data.open[0]
        buy_trigger = open_today + self.params.k1 * range_
        sell_trigger = open_today - self.params.k2 * range_
        
        #print(f"{self.data.datetime.date(0)} | Open: {open_today:.2f} | Close: {self.data.close[0]:.2f} | BuyTrigger: {buy_trigger:.2f} | SellTrigger: {sell_trigger:.2f}")
        #input()

        if not self.position:
            if self.data.close[0] > buy_trigger:
                self.buy_price = self.data.close[0]
                self.order = self.buy()
                self.total_trades += 1
            elif self.data.close[0] < sell_trigger:
                self.buy_price = self.data.close[0]
                self.order = self.sell()
                self.total_trades += 1
        else:
            # Close after 1 day
            if self.position.size > 0 and self.data.close[0] > self.buy_price:
                self.win_count += 1
            elif self.position.size < 0 and self.data.close[0] < self.buy_price:
                self.win_count += 1
            self.close()
        if not hasattr(self, 'equity_curve'):
            self.equity_curve = []

        self.equity_curve.append((self.data.datetime.datetime(0), self.broker.getvalue()))

# Main execution
if __name__ == "__main__":
    df = load_data(
        pred_file='real_prediction_37.npy',
        #pred_file = 'real_prediction_55.npy',
        scaler_file='financial_data_daily_close_dayOnly_scaler_params_minmax.npz',
        #scaler_file = 'financial_data_daily_dayOnly_Cont_scaler_params_minmax.npz',
        price_csv='price_data_2024.csv',
        #price_csv = 'financial_data_daily_dayOnly_Cont.csv',
        scale_type='MinMax'
    )

    initial_price = df['Open'].iloc[0]
    margin_frac = max(23_000 / initial_price, 1 / 5)

    results = {}
    for label, mode in [('Both', 'both'), ('Long-only', 'long'), ('Short-only', 'short')]:
        MTXStrategy.mode = mode
        bt_test = Backtest(
            df,
            MTXStrategy,
            cash=1_000_000,
            commission=lambda p, q: 17.5 + abs(p * q) * 0.00002,
            trade_on_close=False,
            margin=margin_frac
        )
        stats = bt_test.run()
        results[label] = stats
        print(f"\n=== {label} Strategy ===")
        print(stats.to_string())

    # Backtrader Dual Thrust run
    '''bt_df = df.copy()
    bt_df_bt = bt_df.rename(columns={'Open': 'open', 'High': 'high', 'Low': 'low', 'Close': 'close'})
    bt_df_bt['volume'] = 0
    data_feed = bt.feeds.PandasData(dataname=bt_df_bt)

    cerebro = bt.Cerebro()
    cerebro.addstrategy(DualThrustStrategy)
    cerebro.adddata(data_feed)
    cerebro.broker.setcash(1_000_000)

    class MTXCommission(bt.CommInfoBase):
        def _getcommission(self, size, price, pseudoexec):
            return 17.5 + abs(price * size) * 0.00002

    cerebro.broker.addcommissioninfo(MTXCommission())
    cerebro.addobserver(bt.observers.Value)

    cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name='sharpe', timeframe=bt.TimeFrame.Days)
    cerebro.addanalyzer(bt.analyzers.DrawDown, _name='drawdown')
    cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name='trades')
    cerebro.addanalyzer(bt.analyzers.Returns, _name='returns')

    dual_result = cerebro.run()
    # Get the equity curve from the strategy instance
    dual_strat = dual_result[0]
    dual_dates, dual_equity = zip(*dual_strat.equity_curve)
    dual_dates = df.index[:len(dual_equity)]
    
    final_value = cerebro.broker.getvalue()
    returns = dual_strat.analyzers.returns.get_analysis()
    sharpe = dual_strat.analyzers.sharpe.get_analysis()
    drawdown = dual_strat.analyzers.drawdown.get_analysis()
    trade_stats = dual_strat.analyzers.trades.get_analysis()

    print("\n====== Performance Summary ======")
    print(f"Initial Portfolio Value : ${1_000_000:,.2f}")
    print(f"Final Portfolio Value   : ${final_value:,.2f}")
    print(f"Total Return            : {returns.get('rtot', 0)*100:.2f}%")
    #print(f"Sharpe Ratio            : {sharpe.get('sharperatio', 0):.2f}")
    sharpe_ratio = sharpe.get('sharperatio', None)
    if sharpe_ratio is not None:
        print(f"Sharpe Ratio            : {sharpe_ratio:.2f}")
    else:
        print("Sharpe Ratio            : N/A")
    print(f"Max Drawdown            : {drawdown.max.drawdown:.2f}%")
    print(f"Total Trades            : {trade_stats.total.total if trade_stats.total else 0}")
    #print(f"Win Rate                : {(trade_stats.won.total / trade_stats.total.total)*100:.2f}%" 
          #if trade_stats.total and trade_stats.won else "Win Rate: N/A")
    if trade_stats.get('total_trades', 0) > 0:
        # Access trade statistics safely
        print("Win Rate:", trade_stats.won / trade_stats.total)
    else:
        print("No trades were executed.")
    print("=================================\n")'''

    # Plot equity curves
    plt.figure(figsize=(14, 7))
    for label, stats in results.items():
        eq = stats._equity_curve
        plt.plot(eq.index, eq['Equity'], label=label)
        
        eq['Equity'].to_csv(f'{label}_Equity.csv')

    #plt.plot(dual_dates, dual_equity, label='Dual Thrust (Backtrader)', linestyle='--', color='black')
    plt.title('Equity Curves (TWD Notional)')
    plt.xlabel('Date')
    plt.ylabel('Equity (NTD)')
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.show()


