# Dual-Market AI Trading System

### Python | Financial Technology | Automated Testing | Software Engineering

An ongoing software engineering project developing a modular Python-based trading system designed for the United States financial markets and Brazil's B3 exchange.

The project focuses on reliable market-data processing, simulated trade execution, risk management, portfolio tracking, persistent account state, and automated testing.

**Project status:** Active development — Phase 1: Trading Engine

**Trading mode:** Paper trading only. Live trading is disabled.

---

## Project Objectives

The goal is to develop a structured, extensible trading application capable of supporting two separate financial markets while maintaining independent account balances, market configurations, and risk controls.

The longer-term vision includes an AI-assisted decision engine, financial intelligence network, and graphical command center.

## Technical Architecture

The application is organized into modular components:

| Component | Responsibility |
|---|---|
| `config/` | Application and market configuration |
| `data/` | Market data, providers, and quote validation |
| `strategies/` | Trading strategy logic |
| `ai_engine/` | Decision-making infrastructure |
| `markets/` | US and B3 market components |
| `brokers/` | Broker integration architecture |
| `paper_trading/` | Simulated trade execution and persistence |
| `risk_management/` | Position risk and trading safeguards |
| `portfolio/` | Account equity and performance tracking |
| `monitoring/` | Trading dashboard and monitoring |
| `tests/` | Automated unit tests |

## Implemented Components

The project has developed the following functionality:

- Modular Python application architecture.
- Separate US and Brazilian market components.
- Market data provider infrastructure.
- Quote freshness validation.
- Scalping strategy implementation.
- Paper-trading simulation engine.
- Trade history and account state persistence.
- Stop-loss and take-profit mechanisms.
- Daily loss tracking and reset logic.
- Position risk management.
- Portfolio management.
- Performance tracking.
- Command-line monitoring dashboard.
- Automated unit tests.

## Engineering and Reliability

Development emphasizes:

- Modular and maintainable code.
- Input validation and error handling.
- Persistent account state.
- Automated regression testing.
- Market data freshness checks.
- Duplicate trade and candle protection.
- Independent market configurations.
- Risk controls and execution safeguards.

## Current Development Status

The trading engine is under active development.

Current priorities include:

1. Completing integration of the performance tracker.
2. Verifying emergency-stop enforcement throughout the execution path.
3. Completing US market-data and paper-execution integration.
4. Integrating B3 historical market data.
5. Completing end-to-end testing.
6. Conducting extended paper-trading validation.

The automated test suite previously reached 229 passing tests. A fresh test run will be performed as part of the next development milestone.

## Future Development Roadmap

### Phase 2 — JARVIS Command Center
- Graphical trading dashboard.
- US and B3 market monitoring.
- Voice commands.
- Emergency trading shutdown controls.
- Portfolio and performance visualization.

### Phase 3 — AI Decision Intelligence
- Independent Bull/Bear analysis.
- Market regime detection.
- Multi-timeframe analysis.
- Probability calibration.
- Portfolio intelligence.
- Predictive event-impact analysis.
- Historical prediction tracking.
- Final decision validation.

### Phase 4 — Financial Intelligence Network
- Financial news and RSS integration.
- SEC, CVM, and B3 information sources.
- Company announcements and filings.
- Government and regulatory information.
- Macroeconomic data.
- Connections between events, companies, tickers, and sectors.

### Phase 5 — Validation and Deployment
- Extended paper-trading trials.
- Reliability and performance evaluation.
- Security reviews.
- Broker integration validation.
- Controlled deployment assessment.

## Technology Stack

- Python
- JSON
- REST API integration
- Python standard library
- `unittest`
- Modular application architecture

## Development Philosophy

This project is being developed incrementally, with an emphasis on testing, reliability, maintainability, and controlled integration.

The objective is not simply to build a trading application, but to demonstrate sound software engineering practices through a substantial, evolving project.

---

**Developer:** Joseph F. Cooney

**GitHub:** https://github.com/josephfcooney

**LinkedIn:** https://www.linkedin.com/in/josephfranciscooney

*This repository documents an ongoing software engineering project. Features described in future development phases are planned and are not represented as completed functionality.*
