import pandas as pd
import requests
from datetime import datetime, timedelta

def get_5min_klines(symbol, start_date, end_date):
    url = 'https://api.binance.com/api/v3/klines'
    interval = '5m'
    all_data = []
    batch_days = 10  # fetch 10 days per batch
    batch_ms = batch_days * 24 * 60 * 60 * 1000
    start_ts = int(start_date.timestamp() * 1000)
    end_ts = int(end_date.timestamp() * 1000)
    while start_ts < end_ts:
        batch_end_ts = min(start_ts + batch_ms, end_ts)
        params = {
            'symbol': symbol,
            'interval': interval,
            'startTime': start_ts,
            'endTime': batch_end_ts,
            'limit': 1000
        }
        resp = requests.get(url, params=params)
        resp.raise_for_status()
        data = resp.json()
        if not data:
            break
        all_data.extend(data)
        last_candle_ts = data[-1][0]
        if last_candle_ts == start_ts:
            break
        start_ts = last_candle_ts + 5*60*1000  # next 5min
    df = pd.DataFrame(all_data, columns=[
        'open_time', 'open', 'high', 'low', 'close', 'volume',
        'close_time', 'qav', 'trades', 'taker_base_vol', 'taker_quote_vol', 'ignore'
    ])
    df['open_time'] = pd.to_datetime(df['open_time'], unit='ms')
    df['close_time'] = pd.to_datetime(df['close_time'], unit='ms')
    for col in ['open', 'high', 'low', 'close', 'volume']:
        df[col] = df[col].astype(float)
    return df

def analyze_best_15min_window(df):
    df['date'] = df['open_time'].dt.date
    df['hour'] = df['open_time'].dt.hour
    df['minute'] = df['open_time'].dt.minute
    # Filter for 08:00 to 08:59
    mask = (df['hour'] == 8)
    window_df = df[mask].copy()
    # Exclude July 2025
    window_df = window_df[~((window_df['open_time'].dt.year == 2025) & (window_df['open_time'].dt.month == 7))]
    window_df = window_df.sort_values(['date', 'open_time'])
    interval_returns = {'08:00-08:15': [], '08:15-08:30': [], '08:30-08:45': [], '08:45-09:00': []}
    for day, group in window_df.groupby('date'):
        group = group.reset_index(drop=True)
        if len(group) == 12:  # 12 x 5min = 1 hour
            # 08:00-08:15
            open1 = group.iloc[0]['open']
            close1 = group.iloc[2]['close']
            r1 = ((close1 - open1) / open1) * 100
            interval_returns['08:00-08:15'].append(r1)
            # 08:15-08:30
            open2 = group.iloc[3]['open']
            close2 = group.iloc[5]['close']
            r2 = ((close2 - open2) / open2) * 100
            interval_returns['08:15-08:30'].append(r2)
            # 08:30-08:45
            open3 = group.iloc[6]['open']
            close3 = group.iloc[8]['close']
            r3 = ((close3 - open3) / open3) * 100
            interval_returns['08:30-08:45'].append(r3)
            # 08:45-09:00
            open4 = group.iloc[9]['open']
            close4 = group.iloc[11]['close']
            r4 = ((close4 - open4) / open4) * 100
            interval_returns['08:45-09:00'].append(r4)
    avg_returns = {k: sum(v)/len(v) if v else 0 for k, v in interval_returns.items()}
    best_interval = max(avg_returns, key=avg_returns.get)
    print("Average returns for each 15-min interval (8am-9am):")
    for k, v in avg_returns.items():
        print(f"{k}: {v:.5f}%")
    print(f"\nBest interval: {best_interval} with average return {avg_returns[best_interval]:.5f}%")
    return avg_returns, best_interval

if __name__ == '__main__':
    symbol = 'ETHUSDT'
    start_date = datetime(2024, 1, 1)
    end_date = datetime(2025, 6, 30, 23, 59)
    df = get_5min_klines(symbol, start_date, end_date)
    print(f"Downloaded {len(df)} rows of 5-min data.")
    avg_returns, best_interval = analyze_best_15min_window(df)

    import numpy as np

# After avg_returns, best_interval = analyze_best_15min_window(df)
# Get the list of returns for the best interval
interval_returns = {'08:00-08:15': [], '08:15-08:30': [], '08:30-08:45': [], '08:45-09:00': []}
for day, group in df[df['hour'] == 8].groupby(df['open_time'].dt.date):
    group = group.reset_index(drop=True)
    if len(group) == 12:
        open2 = group.iloc[3]['open']
        close2 = group.iloc[5]['close']
        r2 = ((close2 - open2) / open2) * 100
        interval_returns['08:15-08:30'].append(r2)
returns = interval_returns[best_interval]
returns = np.array(returns)

# Annualize the return (assuming 252 trading days/year)
mean_daily = np.mean(returns) / 100
annualized_return = (1 + mean_daily) ** 252 - 1

# Win rate
win_rate = np.mean(returns > 0) * 100

# Compounded investment
capital = 1_000_000
for r in returns:
    capital *= (1 + r/100)
final_value = capital

print(f"\nStats for best interval ({best_interval}):")
print(f"  Number of days: {len(returns)}")
print(f"  Mean daily return: {np.mean(returns):.5f}%")
print(f"  Annualized return: {annualized_return*100:.2f}%")
print(f"  Win rate: {win_rate:.2f}%")
print(f"  Final value if compounded from $1,000,000: ${final_value:,.2f}")