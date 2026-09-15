"""Shared configuration for the StockFusion training pipeline.

All project directories are derived from this file so each script can be run
from either the project root or a notebook/Colab working directory without
depending on a machine-specific absolute path.
"""

from pathlib import Path


# Project paths
PROJECT_ROOT = Path(__file__).resolve().parent
DATA_RAW = PROJECT_ROOT / "data" / "raw"
DATA_PROCESSED = PROJECT_ROOT / "data" / "processed"
MODELS_PATH = PROJECT_ROOT / "models"
OUTPUT_PATH = PROJECT_ROOT / "outputs"
LOGS_PATH = PROJECT_ROOT / "logs"


DATA_RAW_NSE = DATA_RAW / "nse"
DATA_RAW_BSE = DATA_RAW / "bse"
DATA_RAW_INDICES = DATA_RAW / "indices"
DATA_RAW_OPTION = DATA_RAW / "option_chain"
DATA_RAW_NEWS = DATA_RAW / "news"


# Historical data
# yfinance accepts this compact period format and limits each download to the
# latest two years of daily history.
DOWNLOAD_PERIOD = "2y"
INTERVAL = "1d"
CUTOFF_DATE = "2024-09-01"


# Model parameters
SEQUENCE_LENGTH = 60
TRAIN_RATIO = 0.80
VALIDATION_RATIO = 0.10
TEST_RATIO = 0.10

EPOCHS = 50
BATCH_SIZE = 64
LEARNING_RATE = 0.001


# Buy / Hold / Sell labels
BUY_THRESHOLD = 0.02
SELL_THRESHOLD = -0.02


# Populated by prepare_sequences.py after it selects usable numeric features.
# Keeping this as a shared configuration hook also makes downstream inference
# code resilient before a training run has been completed.
FEATURE_COLUMNS: list[str] = []


# NSE NIFTY 50 stocks
NSE_STOCKS = [
    "RELIANCE.NS", "TCS.NS", "INFY.NS", "HDFCBANK.NS", "ICICIBANK.NS",
    "SBIN.NS", "LT.NS", "ITC.NS", "HINDUNILVR.NS", "BHARTIARTL.NS",
    "KOTAKBANK.NS", "AXISBANK.NS", "ASIANPAINT.NS", "MARUTI.NS",
    "BAJFINANCE.NS", "BAJAJFINSV.NS", "HCLTECH.NS", "WIPRO.NS",
    "TECHM.NS", "ULTRACEMCO.NS", "TITAN.NS", "SUNPHARMA.NS",
    "NESTLEIND.NS", "TATAMOTORS.NS", "POWERGRID.NS", "NTPC.NS",
    "ONGC.NS", "COALINDIA.NS", "ADANIENT.NS", "ADANIPORTS.NS",
    "JSWSTEEL.NS", "TATASTEEL.NS", "INDUSINDBK.NS", "CIPLA.NS",
    "DRREDDY.NS", "GRASIM.NS", "HEROMOTOCO.NS", "EICHERMOT.NS",
    "BPCL.NS", "BRITANNIA.NS", "DIVISLAB.NS", "HDFCLIFE.NS",
    "SBILIFE.NS", "BAJAJ-AUTO.NS", "APOLLOHOSP.NS", "SHRIRAMFIN.NS",
    "TRENT.NS", "BEL.NS", "HINDALCO.NS", "M&M.NS",
]


# BSE Sensex stocks
BSE_STOCKS = [
    "RELIANCE.BO", "TCS.BO", "INFY.BO", "HDFCBANK.BO", "ICICIBANK.BO",
    "SBIN.BO", "LT.BO", "ITC.BO", "HINDUNILVR.BO", "BHARTIARTL.BO",
    "KOTAKBANK.BO", "AXISBANK.BO", "ASIANPAINT.BO", "MARUTI.BO",
    "BAJFINANCE.BO", "BAJAJFINSV.BO", "HCLTECH.BO", "WIPRO.BO",
    "TECHM.BO", "ULTRACEMCO.BO", "TITAN.BO", "SUNPHARMA.BO",
    "NESTLEIND.BO", "TATAMOTORS.BO", "POWERGRID.BO", "NTPC.BO",
    "ONGC.BO", "ADANIPORTS.BO", "TATASTEEL.BO", "M&M.BO",
]


# Market indices
INDICES = [
    "^NSEI",       # NIFTY 50
    "^BSESN",      # Sensex
    "^NSEBANK",    # Bank Nifty
    "^INDIAVIX",   # India VIX
]


# Future features retained for compatibility with later integrations.
OPTION_CHAIN_FEATURES = ["PCR", "MAX_PAIN", "CALL_OI", "PUT_OI", "OI_CHANGE"]

SENTIMENT_FEATURES = ["SENTIMENT_SCORE", "POSITIVE_NEWS", "NEGATIVE_NEWS"]
