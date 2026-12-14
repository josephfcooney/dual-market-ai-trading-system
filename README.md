# Dual-Market AI Trading System

**A Python-based trading system engineering portfolio focused on US and Brazilian financial markets.**

This repository presents selected, independently testable components from a larger dual-market trading system under development. It demonstrates software architecture, paper-trading execution, risk management, account persistence, market-data validation, backtesting utilities, and automated testing.

The complete private project contains additional proprietary strategy and intelligence components that are intentionally excluded from this public repository.

## Project Overview

The system is designed around two separate market environments:

- **US Markets:** NYSE and NASDAQ.
- **Brazilian Market:** B3 (Bolsa de Valores do Brasil).

The architecture maintains separate market accounts, currencies, risk controls, and market-time handling.

This public repository contains selected engineering components rather than the complete private trading system.

## Core Engineering Components

### Market Data Management

- Market price storage and retrieval.
- Quote freshness validation.
- Candle tracking and normalization.
- Market-specific timezone handling.

### Paper Trading and Execution

- Simulated trade execution.
- Account balance and position management.
- Entry and exit execution-cost modeling.
- Stop-loss and take-profit monitoring.
- Quote validation before execution.
- Protection against invalid, stale, duplicate, and future-dated quotes.

### Risk Management

- Risk-per-trade controls.
- Maximum position exposure.
- Daily-loss limits.
- Market availability controls.
- Emergency shutdown protection.
- Live-trading safety restrictions.

### Account Persistence

- Persistent account-state storage.
- Trade-history management.
- Account restoration after application restart.
- Validation of corrupted or invalid account records.
- Daily-loss tracking across market sessions.

### Backtesting and Performance Analytics

- Historical candle normalization.
- Execution-cost modeling.
- Performance measurement and analysis.
- Trade statistics and reporting.

## Technology Stack

- Python 3
- Decimal-based financial calculations
- Object-oriented software architecture
- Unit testing with Python's `unittest`
- Market calendar and timezone libraries
- Persistent JSON-based account and trade records

## Automated Testing

The public portfolio has completed a full automated test run:

**169 tests passed, with zero failures and zero errors.**

Testing covers market data, quote freshness, candle processing, portfolio management, risk controls, account persistence, paper execution, market-time conversion, and performance analytics.

The test results represent the current public-copy test run and do not constitute certification of the complete private trading system.

## Safety and Trading Restrictions

This repository is configured for demonstration and paper-trading purposes.

- Live trading is disabled by default.
- Paper execution is disabled by default until explicitly enabled in the demonstration configuration.
- The emergency-stop control blocks new trade entries.
- Existing positions can still be managed and closed.
- B3 execution remains restricted pending the required real-time market-data integration.
- Example account balances and execution costs are demonstration settings, not production recommendations.

**This repository is not presented as a production-ready trading platform.**

## Project Structure

```text
dual-market-ai-trading-system/
├── backtesting/
│   ├── candle_normalizer.py
│   ├── cost_model.py
│   └── performance_analytics.py
├── config/
│   ├── __init__.py
│   └── settings.py
├── data/
│   ├── candle_tracker.py
│   ├── market_data.py
│   └── quote_freshness.py
├── markets/
│   └── market_time.py
├── paper_trading/
│   ├── execution_controller.py
│   └── simulator.py
├── portfolio/
│   ├── performance_tracker.py
│   └── portfolio_manager.py
├── risk_management/
│   └── risk_manager.py
├── tests/
├── requirements.txt
└── README.md
```

## Installation

Clone the repository:

```bash
git clone https://github.com/josephfcooney/dual-market-ai-trading-system.git
cd dual-market-ai-trading-system
```

Install dependencies:

```bash
python3 -m pip install -r requirements.txt
```

## Run Automated Tests

```bash
python3 -m unittest discover -s tests -v
```

## Development Status

This repository represents a selected public engineering portfolio from a larger ongoing project.

Development priorities include expanding market-data integration, strengthening execution safeguards, improving backtesting capabilities, and continuing automated test coverage.

Additional proprietary strategy and intelligence components remain private.

---

**Disclaimer:** This project is provided for software engineering demonstration and educational purposes. It is not financial advice, an investment recommendation, or a guarantee of trading performance.
