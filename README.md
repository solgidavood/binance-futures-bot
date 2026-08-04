# Algorithmic Trading Bot for Binance Futures

This is a Python-based algorithmic trading bot designed to automate futures trading on the **Binance** exchange (USDT-M). It employs a multi-filter strategy to identify high-probability trading opportunities and manages positions with ATR-based risk management.

The bot is built for resilience and performance, featuring parallel scanning of multiple cryptocurrencies and a robust error-handling mechanism to ensure continuous operation. It also includes an interactive HTML dashboard for real-time monitoring when run in environments like Google Colab or Jupyter Notebooks.

## Key Features

-   **Multi-Filter Strategy**: Combines EMA crossovers with Volume, ADX (Average Directional Index), and DMI (Directional Movement Index) filters to qualify trade signals.
-   **Parallel Processing**: Utilizes `concurrent.futures` to scan a large list of symbols simultaneously, significantly reducing the time required for each market scan cycle.
-   **ATR-Based Risk Management**: Automatically calculates and places Stop Loss (SL) and Take Profit (TP) orders based on the Average True Range (ATR), adapting to market volatility.
-   **Resilient Main Loop**: Features robust error handling for network issues and exchange errors, ensuring the bot can run for extended periods without manual intervention.
-   **Interactive Dashboard**: When run in a Jupyter/Colab environment, it displays a clean, real-time HTML dashboard showing account balance, open positions, and top potential trade signals.
-   **Easy Configuration**: All key parameters, including API keys, leverage, and strategy settings, are grouped in a single configuration section for easy modification.

## Technology Stack

-   **Python 3.x**
-   **CCXT**: For interacting with the Binance exchange API.
-   **Pandas**: For data manipulation and analysis of OHLCV data.
-   **Pandas-TA**: For calculating technical indicators like EMA, ATR, and ADX.

## Setup and Configuration

1.  **Clone the Repository:**
```bash
git clone https://github.com/your-username/your-repository-name.git
cd your-repository-name
