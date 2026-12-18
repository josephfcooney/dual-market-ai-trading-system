# Dual-Market AI Trading System

![Python Tests](https://github.com/josephfcooney/dual-market-ai-trading-system/actions/workflows/tests.yml/badge.svg)

**A Python-based trading system engineering portfolio focused on US and Brazilian financial markets.**

This repository presents selected, independently testable components from a larger dual-market trading system under development. It demonstrates software architecture, paper-trading execution, risk management, account persistence, market-data validation, monitoring reliability, backtesting utilities, and automated testing.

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

### Effective Daily Risk Monitoring

- Read-only account snapshot validation and freshness checks.
- Separate USD and BRL realized daily-loss calculations.
- Unrealized-loss estimates using supplied fresh market quotes.
- Estimated exit fees and slippage included in risk calculations.
- Explicit unavailable status for stale, invalid, or missing quote policies.
- No trade execution or modification of persisted account state.

### Account Persistence

- Persistent account-state storage.
- Trade-history management.
- Account restoration after application restart.
- Validation of corrupted or invalid account records.
- Daily-loss tracking across market sessions.

### Monitoring Reliability

- Recovery from individual monitoring-cycle errors without terminating the loop.
- Clearing previously published decisions before requesting fresh market data.
- Publishing new decisions only after a successful fetch and analysis cycle.
- Validation of monitoring polling intervals.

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

**197 tests passed, with zero failures and zero errors.**

Automated testing covers market data, quote freshness, candle processing, portfolio management, risk controls, read-only account snapshots, effective daily-risk monitoring, account persistence, paper execution, market-time conversion, monitoring recovery, stale-decision prevention, and performance analytics.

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
├── monitoring/
│   └── reliability.py
│   ├── account_snapshot.py
│   └── risk_monitor.py
├── paper_trading/
│   ├── execution_controller.py
│   └── simulator.py
├── portfolio/
│   ├── performance_tracker.py
│   └── portfolio_manager.py
├── risk_management/
│   └── risk_manager.py
├── tests/
│   └── test_reliability.py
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

### Latest Development Update — December 16, 2026

The private development workspace completed another round of Phase 1 reliability work:

- Audited the command-line monitoring dashboard and the main application orchestration flow.
- Added a regression test confirming that continuous monitoring recovers and continues after an analysis-cycle error.
- Added a regression test confirming that a market-data failure does not cause previous trading decisions to be reused as if they were current.
- Ran the full private development test suite: **422 tests passed, with zero failures and zero errors**.
- Confirmed that the current monitoring path remains analysis-only: it does not submit trades or initialize paper-execution components.
- Retained the safety configuration: US and B3 trading modes remain PAPER, paper execution remains disabled, and live trading remains disabled.
- Confirmed that B3 still requires real-time market-data integration before execution can be considered.

These latest test results and regression tests belong to the private development workspace; they are not being represented as a test run of the code in this public repository. No proprietary strategy code, credentials, account records, or private source files are included in this update.

Development priorities include expanding market-data integration, strengthening execution safeguards, improving backtesting capabilities, and continuing automated test coverage.

Additional proprietary strategy and intelligence components remain private.

---

**Disclaimer:** This project is provided for software engineering demonstration and educational purposes. It is not financial advice, an investment recommendation, or a guarantee of trading performance.
