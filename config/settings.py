
# Public demonstration configuration.
# These are example defaults, not production trading settings.

# Risk management
RISK_PER_TRADE = 0.01
MAX_POSITION_EXPOSURE = 0.25
MAX_DAILY_LOSS = 0.03

# Market availability
US_MARKET_ENABLED = True
B3_MARKET_ENABLED = True

# Trading safety
EMERGENCY_STOP = False
LIVE_TRADING_ENABLED = False

# Simulated account starting balances
US_STARTING_BALANCE = 100.00
B3_STARTING_BALANCE = 100.00

# Stop-loss and take-profit thresholds
US_STOP_LOSS_PERCENT = 0.01
US_TAKE_PROFIT_PERCENT = 0.02

B3_STOP_LOSS_PERCENT = 0.01
B3_TAKE_PROFIT_PERCENT = 0.02

# Demonstration execution costs
US_TRANSACTION_FEE_RATE = "0"
US_SLIPPAGE_RATE = "0"

B3_TRANSACTION_FEE_RATE = "0"
B3_SLIPPAGE_RATE = "0"

# Paper execution controller
PAPER_EXECUTION_ENABLED = False
US_TRADING_MODE = "PAPER"
US_SYMBOL = "AAPL"
US_MAX_QUOTE_AGE_SECONDS = 15
