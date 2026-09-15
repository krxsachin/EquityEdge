import sys
import os
from pathlib import Path
from typing import Any, Dict
import logging

LOGGER = logging.getLogger(__name__)

BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
ML_MODEL_DIR = BACKEND_DIR / "ml_model"
if str(ML_MODEL_DIR) not in sys.path:
    sys.path.insert(0, str(ML_MODEL_DIR))

MODELS_PATH = ML_MODEL_DIR / "models"


def format_symbol_for_yfinance(symbol: str) -> str:
    cleaned = symbol.strip().upper()
    if cleaned.endswith(".NS") or cleaned.endswith(".BO"):
        return cleaned
    return f"{cleaned}.NS"


def get_stock_prediction(symbol: str, period: str = "6mo") -> Dict[str, Any]:
    """Execute model prediction, indicator extraction, and multi-day trend projections."""
    formatted_ticker = format_symbol_for_yfinance(symbol)

    try:
        from predict import predict_stock

        result = predict_stock(formatted_ticker, models_dir=MODELS_PATH, period=period)
        return result
    except Exception as exc:
        LOGGER.exception("Error executing prediction service for %s: %s", formatted_ticker, exc)
        return {
            "success": False,
            "symbol": formatted_ticker,
            "error": str(exc),
        }


def get_stock_option_chain(symbol: str) -> Dict[str, Any]:
    """Retrieve or generate real-time option chain data matching the model pipeline."""
    formatted_ticker = format_symbol_for_yfinance(symbol)
    try:
        from option_chain import generate_live_option_chain
        import yfinance as yf

        spot_price = None
        try:
            ticker_obj = yf.Ticker(formatted_ticker)
            spot_price = float(ticker_obj.fast_info.get("lastPrice") or 0.0)
        except Exception:
            pass

        vix = 12.5
        try:
            vix_obj = yf.Ticker("^INDIAVIX")
            vix = float(vix_obj.fast_info.get("lastPrice") or 12.5)
        except Exception:
            pass

        data = generate_live_option_chain(formatted_ticker, spot_price=spot_price, vix=vix)
        return data
    except Exception as exc:
        LOGGER.exception("Error retrieving option chain for %s: %s", formatted_ticker, exc)
        return {
            "success": False,
            "symbol": formatted_ticker,
            "error": str(exc),
        }
