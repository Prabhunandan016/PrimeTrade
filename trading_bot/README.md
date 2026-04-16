# Binance Futures Testnet Trading Bot (USDT-M)

A CLI trading bot built with Python for Binance USDT-M Futures Testnet.

It supports MARKET, LIMIT, and STOP-LIMIT orders with:

- input validation
- structured API client layer
- clear CLI output
- robust error handling
- file logging

Base URL:

https://testnet.binancefuture.com

## Features

- Place MARKET orders (BUY and SELL)
- Place LIMIT orders (BUY and SELL)
- Bonus: Place STOP-LIMIT orders
- Optional leverage update per command via `--leverage`
- Pre-checks before order submission:
	- minimum notional check
	- likely margin sufficiency check
- Logs API requests, responses, and errors to `logs/bot.log`

## Project Structure

```text
trading_bot/
|-- bot/
|   |-- __init__.py
|   |-- client.py
|   |-- orders.py
|   |-- validators.py
|   |-- exceptions.py
|   |-- logging_config.py
|-- logs/
|   |-- bot.log
|-- cli.py
|-- config.py
|-- .env.example
|-- README.md
|-- requirements.txt
```

## Prerequisites

- Python 3.x
- Binance Futures Testnet account
- Testnet API key and secret

## Setup (Windows PowerShell)

Run these commands from the project root (the folder that contains `trading_bot`):

```powershell
cd .\trading_bot
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and set your real testnet credentials:

```dotenv
BINANCE_API_KEY=your_binance_testnet_api_key
BINANCE_API_SECRET=your_binance_testnet_api_secret
BINANCE_BASE_URL=https://testnet.binancefuture.com
REQUEST_TIMEOUT=10
RECV_WINDOW=5000
LOG_LEVEL=INFO
```

## How To Run

From inside the `trading_bot` folder:

```powershell
python .\cli.py --help
python .\cli.py place-order --help
```

## Command Reference

```text
python .\cli.py place-order \
	--symbol <SYMBOL> \
	--side <BUY|SELL> \
	--type <MARKET|LIMIT|STOP_LIMIT> \
	--qty <QUANTITY> \
	[--price <PRICE>] \
	[--stop-price <STOP_PRICE>] \
	[--leverage <1-125>]
```

## Examples

MARKET order:

```powershell
python .\cli.py place-order --symbol BTCUSDT --side BUY --type MARKET --qty 0.002 --leverage 20
```

LIMIT order:

```powershell
python .\cli.py place-order --symbol BTCUSDT --side SELL --type LIMIT --qty 0.002 --price 120000 --leverage 20
```

STOP-LIMIT order:

```powershell
python .\cli.py place-order --symbol BTCUSDT --side SELL --type STOP_LIMIT --qty 0.002 --price 79000 --stop-price 79500 --leverage 20
```

## Expected Output

The CLI prints:

1. Order summary
2. API response summary
3. Final status message

Success message:

```text
Order placed successfully
```

Failure message:

```text
Order failed
```

## Logs

Log file:

`logs/bot.log`

Contains:

- validated inputs
- API endpoint calls
- API response previews
- validation errors
- network/API errors

## Troubleshooting

1. Error: Missing BINANCE_API_KEY
- Ensure `.env` exists in the `trading_bot` folder
- Ensure keys are set in `.env` (not only `.env.example`)

2. Error: Order notional is below minimum
- Increase `--qty` or `--price`
- BTCUSDT testnet may require higher notional than expected

3. Error: Likely insufficient margin or code -2019
- Add USDT to Futures wallet in Binance Futures Testnet
- Reduce quantity or increase leverage carefully

4. Error: cannot open file cli.py
- Run from the `trading_bot` directory, or use full path: `python .\trading_bot\cli.py ...`

## Submission Checklist

- Source code included
- README included
- requirements.txt included
- `logs/bot.log` includes one MARKET run and one LIMIT run
- `.env` not committed or shared
- `.env.example` contains only placeholders

## Assumptions

- The app targets Binance Futures Testnet only.
- Final symbol-level precision and trading rules are enforced by Binance.
- STOP_LIMIT is mapped to Binance Futures STOP order with `price` and `stopPrice`.
