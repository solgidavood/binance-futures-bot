# -*- coding: utf-8 -*-

# -----------------------------------------------------------------------------
# Section 1: Automatic Installation of Required Libraries
# -----------------------------------------------------------------------------
import os
import sys
import subprocess

print("Checking and installing required libraries...")
try:
    required_libraries = ['ccxt', 'pandas', 'pandas_ta']
    install_command = [sys.executable, '-m', 'pip', 'install', '-q'] + required_libraries
    subprocess.check_call(install_command)
    print("✅ ccxt, pandas, and pandas_ta libraries are successfully installed or updated.")
except Exception as e:
    print(f"⛔️ An error occurred during library installation: {e}")

print("\n" + "="*60 + "\n")

# -----------------------------------------------------------------------------
# Section 2: Main Bot Logic
# -----------------------------------------------------------------------------
import ccxt
import pandas as pd
import pandas_ta as ta
import time
from pprint import pprint
import concurrent.futures
import traceback
import datetime
from IPython.display import display, HTML, clear_output

# -----------------------------------------------------------------------------
# Binance Futures Trading Bot (Version 10.0 - Dynamic Market Scanner)
# Features: Dynamic symbol scanning, Top-10 dashboard, ADX trend filter,
# ATR risk management, parallel processing, resilient loop, Colab compatible.
# -----------------------------------------------------------------------------

# -----------------------------------------------------------------------------
# --- Bot Settings (Edit this section carefully) ---
# -----------------------------------------------------------------------------
# !!! IMPORTANT !!!
# DO NOT COMMIT YOUR REAL API KEYS TO GITHUB.
API_KEY = "YOUR_API_KEY_HERE"
SECRET_KEY = "YOUR_SECRET_KEY_HERE"

TIMEFRAME = '5m'
MARGIN_AMOUNT_USDT = 4
LEVERAGE = 10
MAX_OPEN_POSITIONS = 1
REQUEST_BATCH_SIZE = 25  # Can be slightly increased due to dynamic list
VOLUME_AVG_PERIOD = 14
VOLUME_MULTIPLIER = 1.5
ATR_PERIOD = 14
ATR_MULTIPLIER = 2.0
TAKE_PROFIT_RATIO = 2.0
MAIN_LOOP_DELAY_SECONDS = 300
RETRY_DELAY_SECONDS = 30

# -----------------------------------------------------------------------------
# --- Bot Functions ---
# -----------------------------------------------------------------------------
exchange = None

def get_html_report_content(top_potentials, open_positions, usdt_balance, last_update_time, console_logs, full_signal_count, total_symbols_scanned):
    """Generates the HTML content for the dashboard."""
    signals_html = ""
    if not top_potentials:
        signals_html = "<tr><td colspan='4' class='no-data'>No potential signals found in this cycle.</td></tr>"
    else:
        for i, signal in enumerate(top_potentials):
            side_text = "LONG" if signal['side'] == 'buy' else "SHORT"
            side_class = "signal-buy" if signal['side'] == 'buy' else "signal-sell"
            symbol_link = f"https://www.tradingview.com/chart/?symbol=BINANCE:{signal['symbol'].replace('/', '')}"
            score_color = 'green' if signal['score'] == 4 else ('orange' if signal['score'] == 3 else 'grey')
            signals_html += f"""
                <tr>
                    <td>{i + 1}</td>
                    <td><a href="{symbol_link}" target="_blank">{signal['symbol']}</a></td>
                    <td class="{side_class}">{side_text}</td>
                    <td style="color:{score_color}; font-weight:bold;">{signal['score']} / 4</td>
                </tr>
            """

    open_positions_html = ""
    if not open_positions:
        open_positions_html = "<tr><td colspan='1' class='no-data'>No open positions currently.</td></tr>"
    else:
        for pos in open_positions:
            symbol_clean = pos['symbol'].replace('/USDT:USDT', '/USDT')
            symbol_link = f"https://www.tradingview.com/chart/?symbol=BINANCE:{symbol_clean.replace('/', '')}"
            open_positions_html += f"<tr><td><a href='{symbol_link}' target='_blank'>{symbol_clean}</a></td></tr>"
    
    logs_html = "<br>".join(console_logs)

    html_content = f"""
    <!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"><title>Trading Bot Dashboard</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; background-color: #f8f9fa; color: #212529; line-height: 1.6; margin: 0; padding: 20px; }}
        .container {{ max-width: 1200px; margin: auto; }}
        .header {{ display: flex; justify-content: space-between; align-items: center; border-bottom: 2px solid #dee2e6; padding-bottom: 15px; margin-bottom: 20px; }}
        .status-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 15px; margin-bottom: 20px; }}
        .status-card {{ background-color: #ffffff; padding: 15px; border-radius: 8px; box-shadow: 0 4px 8px rgba(0,0,0,0.05); text-align: center; }}
        .status-card h3 {{ margin-top: 0; color: #0d6efd; font-size: 1rem; }} .status-card p {{ font-size: 1.2rem; font-weight: 700; margin: 0; }}
        .table-container {{ background-color: #ffffff; padding: 20px; border-radius: 8px; box-shadow: 0 4px 8px rgba(0,0,0,0.05); margin-bottom: 20px; }}
        .log-container {{ background-color: #e9ecef; padding: 15px; border-radius: 8px; font-family: monospace; font-size: 0.85em; max-height: 300px; overflow-y: auto; }}
        h2 {{ border-bottom: 1px solid #dee2e6; padding-bottom: 10px; font-size: 1.2rem;}}
        table {{ width: 100%; border-collapse: collapse; }} th, td {{ padding: 10px 12px; text-align: left; border-bottom: 1px solid #dee2e6; }}
        thead tr {{ background-color: #f1f3f5; }} a {{ color: #0d6efd; text-decoration: none; }}
        .signal-buy {{ color: #198754; font-weight: bold; }} .signal-sell {{ color: #dc3545; font-weight: bold; }}
        .no-data {{ text-align: center; color: #888; padding: 20px; }}
    </style></head><body><div class="container">
        <div class="header"><h1>Trading Bot Dashboard</h1><h1 style="font-size:1rem;">{last_update_time.strftime('%Y-%m-%d %H:%M:%S')}</h1></div>
        <div class="status-grid">
            <div class="status-card"><h3>Balance</h3><p>{usdt_balance:.2f} USDT</p></div>
            <div class="status-card"><h3>Open Positions</h3><p>{len(open_positions)} / {MAX_OPEN_POSITIONS}</p></div>
            <div class="status-card"><h3>Full Signals Found</h3><p>{full_signal_count}</p></div>
            <div class="status-card"><h3>Symbols Scanned</h3><p>{total_symbols_scanned}</p></div>
        </div>
        <div class="table-container"><h2>📊 Top 10 Potential Signals</h2>
            <table><thead><tr><th>#</th><th>Symbol</th><th>Direction</th><th>Score</th></tr></thead><tbody>{signals_html}</tbody></table></div>
        <div class="table-container"><h2>📈 Open Positions</h2>
            <table><thead><tr><th>Symbol</th></tr></thead><tbody>{open_positions_html}</tbody></table></div>
        <div class="table-container"><h2>📜 Activity Log</h2><div class="log-container">{logs_html}</div></div>
    </div></body></html>
    """
    return html_content

def fetch_and_filter_symbols(exchange_instance):
    """Fetches all markets from the exchange and filters for active USDT perpetual futures."""
    print("Fetching and filtering markets from Binance...")
    exchange_instance.load_markets()
    all_markets = exchange_instance.markets
    filtered_symbols = []
    for symbol, market in all_markets.items():
        if market.get('swap') and market.get('quote') == 'USDT' and market.get('active'):
            filtered_symbols.append(symbol)
    print(f"✅ Found {len(filtered_symbols)} active USDT perpetual futures markets.")
    return filtered_symbols

def set_leverage_for_all(symbols, leverage):
    """Sets leverage for all provided symbols, skipping any that fail."""
    print("Setting leverage for all active symbols...")
    for symbol in symbols:
        try:
            exchange.set_leverage(leverage, symbol)
            time.sleep(0.05) # Brief pause to respect rate limits on this operation
        except ccxt.ExchangeError:
            continue # Silently skip symbols where leverage setting fails
    print("Leverage setting complete.")

def get_market_data(symbol, timeframe):
    try:
        bars = exchange.fetch_ohlcv(symbol, timeframe, limit=200)
        df = pd.DataFrame(bars, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        return df
    except Exception: return None

def calculate_indicators(df):
    if df is None or len(df) < 100: return None
    df.ta.ema(length=50, append=True)
    df.ta.ema(length=100, append=True)
    df.ta.atr(length=ATR_PERIOD, append=True)
    df[f'volume_avg_{VOLUME_AVG_PERIOD}'] = df['volume'].rolling(window=VOLUME_AVG_PERIOD).mean()
    df.ta.adx(length=14, append=True)
    return df

def get_open_positions():
    try:
        positions = exchange.fetch_positions(None, {'type': 'future'})
        return [p for p in positions if float(p.get('contracts', 0)) != 0]
    except Exception: return []

def open_position(symbol, side, amount_usdt, leverage, atr_value):
    try:
        market = exchange.market(symbol)
        ticker = exchange.fetch_ticker(symbol)
        last_price = ticker['last']
        amount_to_order = (amount_usdt * leverage) / last_price
        if amount_to_order < market['limits']['amount']['min']:
            print(f"Cancelled: Calculated amount for {symbol} is below minimum.")
            return False
        final_amount = exchange.amount_to_precision(symbol, amount_to_order)
        print(f"Submitting {side.upper()} order for {symbol} | Amount: {final_amount}")
        order = exchange.create_order(symbol, 'market', side, final_amount)
        print("✅ Main position opened!")
        if order and order.get('status') == 'closed' and order.get('filled', 0) > 0:
            entry_price = order['average']
            sl_distance = atr_value * ATR_MULTIPLIER
            tp_distance = sl_distance * TAKE_PROFIT_RATIO
            if side == 'buy':
                sl_price, tp_price = entry_price - sl_distance, entry_price + tp_distance
                sl_tp_side = 'sell'
            else:
                sl_price, tp_price = entry_price + sl_distance, entry_price - tp_distance
                sl_tp_side = 'buy'
            
            sl_price_formatted = exchange.price_to_precision(symbol, sl_price)
            tp_price_formatted = exchange.price_to_precision(symbol, tp_price)

            sl_params = {'stopPrice': sl_price_formatted, 'reduceOnly': True, 'type': 'STOP_MARKET'}
            tp_params = {'stopPrice': tp_price_formatted, 'reduceOnly': True, 'type': 'TAKE_PROFIT_MARKET'}
            
            print(f"Setting SL for {symbol} at {sl_price_formatted}...")
            exchange.create_order(symbol, 'market', sl_tp_side, order['filled'], params=sl_params)
            print("✅ Stop Loss (SL) set.")
            
            print(f"Setting TP for {symbol} at {tp_price_formatted}...")
            exchange.create_order(symbol, 'market', sl_tp_side, order['filled'], params=tp_params)
            print("✅ Take Profit (TP) set.")
            return True
        else:
            print(f"⚠️ Warning: Main order for {symbol} did not execute as expected.")
            return False
    except Exception as e:
        print(f"⛔️ Error opening position for {symbol}: {e}")
        return False

def analyze_symbol(symbol):
    df = get_market_data(symbol, TIMEFRAME)
    if df is None: return None
    df = calculate_indicators(df)
    
    required_cols = ['EMA_100', f'ATRr_{ATR_PERIOD}', f'volume_avg_{VOLUME_AVG_PERIOD}', 'ADX_14', 'DMP_14', 'DMN_14']
    if df is None or not all(col in df.columns for col in required_cols) or df.iloc[-2].isnull().any():
        return None
        
    prev = df.iloc[-2]
    before_prev = df.iloc[-3]

    ema_cross_up = prev['EMA_50'] > prev['EMA_100'] and before_prev['EMA_50'] <= before_prev['EMA_100']
    ema_cross_down = prev['EMA_50'] < prev['EMA_100'] and before_prev['EMA_50'] >= before_prev['EMA_100']
    if not (ema_cross_up or ema_cross_down): return None

    score, side = 1, 'buy' if ema_cross_up else 'sell'
    if prev['volume'] > prev[f'volume_avg_{VOLUME_AVG_PERIOD}'] * VOLUME_MULTIPLIER: score += 1
    if prev['ADX_14'] > 25: score += 1
    di_condition = (side == 'buy' and prev['DMP_14'] > prev['DMN_14']) or \
                   (side == 'sell' and prev['DMN_14'] > prev['DMP_14'])
    if di_condition: score += 1

    return {'symbol': symbol, 'side': side, 'score': score, 'atr_value': prev[f'ATRr_{ATR_PERIOD}'], 'is_full_signal': score == 4}

# -----------------------------------------------------------------------------
# --- Main Bot Loop ---
# -----------------------------------------------------------------------------
def main():
    global exchange 
    console_logs = []
    def log_and_print(message):
        print(message)
        console_logs.append(str(message))

    while True:
        console_logs.clear()
        all_symbols = []
        try:
            log_and_print("\n" + "="*60)
            log_and_print(f"🕰️  {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} - Connecting to Binance...")

            exchange = ccxt.binance({'apiKey': API_KEY, 'secret': SECRET_KEY, 'options': {'defaultType': 'future'}, 'enableRateLimit': True})
            balance = exchange.fetch_balance(params={'type': 'future'})
            usdt_balance = balance.get('USDT', {}).get('free', 0.0)
            log_and_print(f"✅ Connection successful. Balance: {usdt_balance:.2f} USDT")

            all_symbols = fetch_and_filter_symbols(exchange)
            set_leverage_for_all(all_symbols, LEVERAGE)
            
            log_and_print(f"\nStarting new scan...")
            open_positions = get_open_positions()
            log_and_print(f"Open positions: {len(open_positions)} / {MAX_OPEN_POSITIONS}")
            
            clear_output(wait=True)
            display(HTML(get_html_report_content([], open_positions, usdt_balance, datetime.datetime.now(), [], 0, len(all_symbols))))

            if len(open_positions) >= MAX_OPEN_POSITIONS:
                log_and_print("Position capacity is full. Waiting for the next cycle...")
                time.sleep(MAIN_LOOP_DELAY_SECONDS)
                continue
            
            open_symbols = [p['symbol'] for p in open_positions]
            symbols_to_scan = [s for s in all_symbols if s not in open_symbols]
            log_and_print(f"Scanning {len(symbols_to_scan)} symbols in parallel...")
            all_analysis_results = []
            
            def chunks(lst, n):
                for i in range(0, len(lst), n): yield lst[i:i + n]

            for i, batch in enumerate(list(chunks(symbols_to_scan, REQUEST_BATCH_SIZE))):
                log_and_print(f"  -> Processing batch {i+1}...")
                with concurrent.futures.ThreadPoolExecutor() as executor:
                    results = executor.map(analyze_symbol, batch)
                    all_analysis_results.extend([r for r in results if r])
                time.sleep(1)

            found_signals = [s for s in all_analysis_results if s['is_full_signal']]
            top_10_potentials = sorted(all_analysis_results, key=lambda x: x['score'], reverse=True)[:10]
            log_and_print(f"\nScan complete. Found {len(found_signals)} full signals.")

            if found_signals:
                for signal in sorted(found_signals, key=lambda x: x['score'], reverse=True):
                    if len(get_open_positions()) >= MAX_OPEN_POSITIONS: break
                    log_and_print(f"\n🔥 Full Signal: {signal['symbol']} ({signal['side'].upper()})")
                    if open_position(signal['symbol'], signal['side'], MARGIN_AMOUNT_USDT, LEVERAGE, signal['atr_value']):
                        time.sleep(10) # Wait a bit after a successful order
            
            final_open_positions = get_open_positions()
            final_balance = exchange.fetch_balance(params={'type': 'future'}).get('USDT', {}).get('free', 0.0)
            clear_output(wait=True)
            display(HTML(get_html_report_content(top_10_potentials, final_open_positions, final_balance, datetime.datetime.now(), console_logs, len(found_signals), len(all_symbols))))

            log_and_print(f"\n✔️ Cycle finished. Waiting {MAIN_LOOP_DELAY_SECONDS // 60} minutes...")
            time.sleep(MAIN_LOOP_DELAY_SECONDS)

        except (ccxt.NetworkError, ccxt.ExchangeNotAvailable, ccxt.RequestTimeout) as e:
            log_and_print(f"\n❌ Connection lost: {e}. Retrying...")
            time.sleep(RETRY_DELAY_SECONDS)
        except Exception as e:
            log_and_print(f"\n⛔️ An unexpected error occurred: {e}")
            log_and_print(traceback.format_exc())
            time.sleep(RETRY_DELAY_SECONDS)

if __name__ == '__main__':
    try:
        if API_KEY == "YOUR_API_KEY_HERE" or SECRET_KEY == "YOUR_SECRET_KEY_HERE":
            print("⛔️ WARNING: Please replace the placeholder API keys before running.")
        else:
            main()
    except ccxt.AuthenticationError:
        print("⛔️ Authentication Error: The API Key or Secret Key is invalid.")
    except KeyboardInterrupt:
        print("\n⏹️ Bot execution stopped by user.")