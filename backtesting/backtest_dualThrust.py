'''import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from backtesting import Backtest, Strategy

# Load your daily price data
df = pd.read_csv('price_data_2024.csv', parse_dates=['Date'])
df.rename(columns=str.strip, inplace=True)
df = df.rename(columns={
    'Open': 'Open',
    'High': 'High',
    'Low': 'Low',
    'Close': 'Close'
})
df = df[['Date', 'Open', 'High', 'Low', 'Close']].copy()
df = df.set_index('Date')

# Scale index points to NTD notional (MTX multiplier is 50)
for col in ['Open', 'High', 'Low', 'Close']:
    df[col] = df[col] * 50


# Dual Thrust Strategy
class DualThrustDaily(Strategy):
    n_days = 5
    k1 = 0.4
    k2 = 0.4

    def init(self):
        high = pd.Series(self.data.High).shift(1)
        low = pd.Series(self.data.Low).shift(1)
        close = pd.Series(self.data.Close).shift(1)

        hh = high.rolling(self.n_days).max()
        lc = close.rolling(self.n_days).min()
        hc = close.rolling(self.n_days).max()
        ll = low.rolling(self.n_days).min()

        range_val = pd.concat([hh - lc, hc - ll], axis=1).max(axis=1)

        buy_trigger = self.data.Open + self.k1 * range_val
        sell_trigger = self.data.Open - self.k2 * range_val

        # Convert to NumPy for safe indexing with [-1]
        self.buy_trigger = buy_trigger.to_numpy()
        self.sell_trigger = sell_trigger.to_numpy()

    def next(self):
        if self.position:
            self.position.close()

        close = self.data.Close[-1]
        if close > self.buy_trigger[-1]:
            self.buy()
        elif close < self.sell_trigger[-1]:
            self.sell()


# Run Backtest
initial_price = df['Open'].iloc[0]
margin_frac = max(44750 / initial_price, 1 / 5)

bt = Backtest(
    df,
    DualThrustDaily,
    cash=2_000_000,
    commission=lambda p, q: 17.5 + abs(p * q) * 0.00002,
    margin=margin_frac,
    trade_on_close=False,
    exclusive_orders=True
)

print("--- Running Backtest ---")
stats = bt.run()
print(stats)


# Plot Equity, Trigger Lines, and Actual Close Price
equity = stats._equity_curve.set_index(df.index[-len(stats._equity_curve):])
trigger_df = pd.DataFrame({
    'Buy Trigger': stats._strategy.buy_trigger[-len(equity):],
    'Sell Trigger': stats._strategy.sell_trigger[-len(equity):],
    'Close Price': df['Close'][-len(equity):]
}, index=equity.index)

plt.figure(figsize=(15, 8))

# Plot Equity Curve
plt.plot(equity['Equity'], label='Equity Curve', color='black', linewidth=2)

# Plot Actual Price and Triggers
plt.plot(trigger_df['Close Price'], label='Close Price (Actual)', color='blue', alpha=0.6)
plt.plot(trigger_df['Buy Trigger'], label='Buy Trigger', linestyle='--', color='green', alpha=0.7)
plt.plot(trigger_df['Sell Trigger'], label='Sell Trigger', linestyle='--', color='red', alpha=0.7)

# Final touches
plt.title('Dual Thrust Strategy vs Price & Triggers')
plt.xlabel('Date')
plt.ylabel('NTD Notional')
plt.legend()
plt.grid(True)
plt.tight_layout()
plt.show()'''
import backtrader as bt
import pandas as pd
import matplotlib.pyplot as plt


# Step 1: Define Dual Thrust Strategy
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
        self.equity_curve = []

    def next(self):
        self.equity_curve.append(self.broker.getvalue())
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


# Step 2: Load your CSV (make sure to update filename if needed)
data = pd.read_csv('price_data_2024.csv', parse_dates=['Date'])
#data = pd.read_csv('financial_data_daily_dayOnly_Cont.csv', parse_dates=['Date'])
for col in ['Open', 'High', 'Low', 'Close']:
    data[col] = data[col] * 50
data.set_index('Date', inplace=True)


data_feed = bt.feeds.PandasData(dataname=data)

# Step 3: Backtest Engine
cerebro = bt.Cerebro()
cerebro.addstrategy(DualThrustStrategy, k1=0.14, k2=0.2, n=1)
cerebro.adddata(data_feed)
cerebro.broker.setcash(1_000_000)

# Define custom commission logic
class MTXCommission(bt.CommInfoBase):
    params = (
        ('stocklike', False),  # backtrader expects this param
    )

    def __init__(self, commission_func):
        super().__init__()
        self.commission_func = commission_func
        self._stocklike = self.p.stocklike   

    def _getcommission(self, size, price, pseudoexec):
        return self.commission_func(price, size)
    def get_margin(self, price):
        return 44750

def mtx_fee(price, size):
    return 17.5 + abs(price * size) * 0.00002

# Use it in backtest
commission_info = MTXCommission(commission_func=mtx_fee)
cerebro.broker.addcommissioninfo(commission_info)
#cerebro.broker.setcommission(commission=0.001)

# Step 4: Add analyzers
cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name='sharpe', timeframe=bt.TimeFrame.Days)
cerebro.addanalyzer(bt.analyzers.DrawDown, _name='drawdown')
cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name='trades')
cerebro.addanalyzer(bt.analyzers.Returns, _name='returns')

# Step 5: Run
print("Running backtest...")
results = cerebro.run()
strat = results[0]

# Step 6: Output Stats
init_value = 1_000_000
final_value = cerebro.broker.getvalue()
returns = strat.analyzers.returns.get_analysis()
sharpe = strat.analyzers.sharpe.get_analysis()
drawdown = strat.analyzers.drawdown.get_analysis()
trade_stats = strat.analyzers.trades.get_analysis()

print("\n====== Performance Summary ======")
print(f"Initial Portfolio Value : ${init_value:,.2f}")
print(f"Final Portfolio Value   : ${final_value:,.2f}")
print(f"Total Return            : {returns.get('rtot', 0)*100:.2f}%")
print(f"Sharpe Ratio            : {sharpe.get('sharperatio', 0):.2f}")
print(f"Max Drawdown            : {drawdown.max.drawdown:.2f}%")
print(f"Total Trades            : {trade_stats.total.total if trade_stats.total else 0}")
print(f"Win Rate                : {(trade_stats.won.total / trade_stats.total.total)*100:.2f}%" 
      if trade_stats.total and trade_stats.won else "Win Rate: N/A")
print("=================================\n")

equity_curve = pd.DataFrame({
    'Time Step': range(len(strat.equity_curve)),  # Time step (index)
    'Equity': strat.equity_curve
})
equity_curve.to_csv('dualThrust_Equity.csv', index=False)

# Step 7: Plot
cerebro.plot()

plt.figure(figsize=(12, 6))
plt.plot(strat.equity_curve, label='Equity Curve', color='blue')
plt.title('Equity Curve')
plt.xlabel('Time Step')
plt.ylabel('Portfolio Value (NTD)')
plt.legend()
plt.grid(True)
plt.tight_layout()
plt.show()


'''import backtrader as bt
import pandas as pd

# Your Dual Thrust Strategy unchanged
class DualThrustStrategy(bt.Strategy):
    params = (
        ('k1', 0.5),
        ('k2', 0.5),
        ('n', 4),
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
            if self.position.size > 0 and self.data.close[0] > self.buy_price:
                self.win_count += 1
            elif self.position.size < 0 and self.data.close[0] < self.buy_price:
                self.win_count += 1
            self.close()

# Commission class unchanged
class MTXCommission(bt.CommInfoBase):
    params = (
        ('stocklike', False),
    )

    def __init__(self, commission_func):
        super().__init__()
        self.commission_func = commission_func
        self._stocklike = self.p.stocklike

    def _getcommission(self, size, price, pseudoexec):
        return self.commission_func(price, size)

    def get_margin(self, price):
        return 44750  # Your margin

def mtx_fee(price, size):
    return 17.5 + abs(price * size) * 0.00002

# Load data once
data = pd.read_csv('price_data_2024.csv', parse_dates=['Date'])
for col in ['Open', 'High', 'Low', 'Close']:
    data[col] = data[col] * 50
data.set_index('Date', inplace=True)
data_feed = bt.feeds.PandasData(dataname=data)

# Define grid search parameters
k1_values = [round(x, 2) for x in [i * 0.01 for i in range(10, 51)]]
k2_values = [round(x, 2) for x in [i * 0.01 for i in range(10, 51)]]
n_values = [1, 2, 3, 4, 5]

results = []

print("Starting grid search...")

for k1 in k1_values:
    for k2 in k2_values:
        for n in n_values:
            cerebro = bt.Cerebro()
            cerebro.addstrategy(DualThrustStrategy, k1=k1, k2=k2, n=n)
            cerebro.adddata(data_feed)
            cerebro.broker.setcash(1_000_000)
            commission_info = MTXCommission(commission_func=mtx_fee)
            cerebro.broker.addcommissioninfo(commission_info)

            # Add analyzers to get returns
            cerebro.addanalyzer(bt.analyzers.Returns, _name='returns')

            results_run = cerebro.run()
            strat = results_run[0]
            returns = strat.analyzers.returns.get_analysis()
            total_return = returns.get('rtot', 0)

            results.append({
                'k1': k1,
                'k2': k2,
                'n': n,
                'total_return': total_return
            })
            print(f"Tested k1={k1}, k2={k2}, n={n} -> Total Return: {total_return*100:.2f}%")

# Sort by total return descending
results.sort(key=lambda x: x['total_return'], reverse=True)

print("\nTop 5 parameter sets by total return:")
for res in results[:5]:
    print(res)'''

