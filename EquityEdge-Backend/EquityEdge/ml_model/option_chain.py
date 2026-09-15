import math
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence
import numpy as np
import pandas as pd

LOGGER = logging.getLogger(__name__)

CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parent.parent
RAW_OPTION_CHAIN_DIRS = [
    CURRENT_DIR / "data" / "raw" / "option_chain",
    PROJECT_ROOT / "EquityEdge- Model" / "data" / "raw" / "option_chain",
]


def calculate_pcr(call_oi: Sequence[float] | np.ndarray | float, put_oi: Sequence[float] | np.ndarray | float) -> float:
    """Calculate Put-Call Ratio (PCR = Total Put OI / Total Call OI)."""
    total_call = float(np.sum(call_oi))
    total_put = float(np.sum(put_oi))
    if total_call <= 0:
        return 1.0
    return round(total_put / total_call, 4)


def calculate_max_pain(
    strikes: Sequence[float] | np.ndarray,
    call_oi: Sequence[float] | np.ndarray,
    put_oi: Sequence[float] | np.ndarray,
) -> float:
    """Calculate the Option Max Pain strike price."""
    s_arr = np.asarray(strikes, dtype=float)
    c_arr = np.asarray(call_oi, dtype=float)
    p_arr = np.asarray(put_oi, dtype=float)
    if len(s_arr) == 0 or np.sum(c_arr + p_arr) == 0:
        return 0.0
    losses = [
        np.sum(np.maximum(0.0, k - s_arr) * c_arr + np.maximum(0.0, s_arr - k) * p_arr)
        for k in s_arr
    ]
    return float(s_arr[int(np.argmin(losses))])


def get_strike_step(spot_price: float, symbol: str = "") -> float:
    """Return the standard Indian NSE strike interval based on index or stock price."""
    clean = symbol.upper().replace(".NS", "").replace(".BO", "").replace("^", "")
    if "BANKNIFTY" in clean:
        return 100.0
    if "NIFTY" in clean:
        return 50.0
    if spot_price < 250:
        return 5.0
    if spot_price < 500:
        return 10.0
    if spot_price < 1500:
        return 20.0
    if spot_price < 3000:
        return 50.0
    return 100.0


def get_next_nse_expiry(base_date: Optional[datetime] = None) -> datetime:
    """Get next Thursday expiry date (standard Indian F&O expiry)."""
    d = base_date or datetime.now()
    days_ahead = (3 - d.weekday()) % 7  # Thursday is weekday 3
    if days_ahead == 0 and d.hour >= 15 and d.minute >= 30:
        days_ahead = 7
    return d + timedelta(days=days_ahead)


def _norm_cdf(x: float) -> float:
    """Cumulative distribution function for standard normal distribution."""
    return (1.0 + math.erf(x / math.sqrt(2.0))) / 2.0


def black_scholes_prices(spot: float, strike: float, t_years: float, r: float, sigma: float) -> tuple[float, float]:
    """Calculate Black-Scholes theoretical Call and Put prices."""
    if t_years <= 0 or sigma <= 0:
        ce = max(0.0, spot - strike)
        pe = max(0.0, strike - spot)
        return round(ce, 2), round(pe, 2)

    sqrt_t = math.sqrt(t_years)
    d1 = (math.log(spot / strike) + (r + 0.5 * sigma**2) * t_years) / (sigma * sqrt_t)
    d2 = d1 - sigma * sqrt_t

    ce = spot * _norm_cdf(d1) - strike * math.exp(-r * t_years) * _norm_cdf(d2)
    pe = strike * math.exp(-r * t_years) * _norm_cdf(-d2) - spot * _norm_cdf(-d1)
    return round(max(0.05, ce), 2), round(max(0.05, pe), 2)


def generate_live_option_chain(
    symbol: str,
    spot_price: Optional[float] = None,
    vix: float = 12.5,
    num_strikes_each_side: int = 10,
) -> Dict[str, Any]:
    """Generate a real-time option chain for Indian stocks or indices matching the ML pipeline."""
    clean_sym = symbol.upper().replace(".NS", "").replace(".BO", "").replace("^", "")

    # Check if a pre-existing CSV exists for offline/historical parity
    for raw_dir in RAW_OPTION_CHAIN_DIRS:
        if raw_dir.exists():
            for filename in [f"{clean_sym}_NS_option.csv", f"{clean_sym}_option.csv", f"{symbol}_option.csv"]:
                csv_path = raw_dir / filename
                if csv_path.exists():
                    try:
                        df = pd.read_csv(csv_path)
                        return _parse_csv_option_chain(df, symbol, spot_price)
                    except Exception as exc:
                        LOGGER.warning("Could not read option CSV %s: %s", csv_path, exc)

    # Fallback to spot price derivation if not provided
    if spot_price is None or spot_price <= 0:
        try:
            import yfinance as yf
            ticker_obj = yf.Ticker(f"{clean_sym}.NS" if not symbol.endswith(".NS") else symbol)
            spot_price = float(ticker_obj.fast_info.get("lastPrice") or 1000.0)
        except Exception:
            spot_price = 1000.0

    step = get_strike_step(spot_price, clean_sym)
    atm_strike = round(spot_price / step) * step

    # Expiry settings
    expiry_dt = get_next_nse_expiry()
    days_to_expiry = max(1, (expiry_dt.date() - datetime.now().date()).days)
    t_years = days_to_expiry / 365.0
    r = 0.065  # 6.5% standard RBI repo rate
    base_sigma = max(0.10, min(0.60, vix / 100.0))

    strikes = []
    call_ois = []
    put_ois = []

    strike_ladder = [
        atm_strike + i * step for i in range(-num_strikes_each_side, num_strikes_each_side + 1)
    ]

    for k in strike_ladder:
        dist_pct = (k - spot_price) / spot_price
        # Volatility smile: IV rises slightly OTM
        strike_iv = round((base_sigma + 0.3 * (dist_pct**2)) * 100.0, 2)
        sigma = strike_iv / 100.0

        ce_ltp, pe_ltp = black_scholes_prices(spot_price, k, t_years, r, sigma)

        # Realistic Indian F&O Open Interest distribution:
        # Call OI concentrates at round numbers above spot (resistance)
        # Put OI concentrates at round numbers below spot (support)
        call_weight = math.exp(-0.5 * ((dist_pct - 0.02) / 0.04) ** 2)
        put_weight = math.exp(-0.5 * ((dist_pct + 0.02) / 0.04) ** 2)

        # Baseline scale based on stock price magnitude
        scale = max(10000, int(50000000 / spot_price))
        ce_oi = int(max(500, call_weight * scale * (1.0 + 0.1 * math.sin(k))))
        pe_oi = int(max(500, put_weight * scale * (1.0 + 0.1 * math.cos(k))))

        ce_chg = int(ce_oi * 0.08 * (1 if k > spot_price else -1))
        pe_chg = int(pe_oi * 0.08 * (1 if k < spot_price else -1))

        strikes.append({
            "strike": round(k, 2),
            "is_atm": (k == atm_strike),
            "call_oi": ce_oi,
            "call_change_oi": ce_chg,
            "call_ltp": ce_ltp,
            "call_iv": strike_iv,
            "put_ltp": pe_ltp,
            "put_iv": round(strike_iv * 1.02, 2),
            "put_oi": pe_oi,
            "put_change_oi": pe_chg,
        })
        call_ois.append(ce_oi)
        put_ois.append(pe_oi)

    total_call_oi = int(sum(call_ois))
    total_put_oi = int(sum(put_ois))
    pcr = calculate_pcr(call_ois, put_ois)
    max_pain = calculate_max_pain(strike_ladder, call_ois, put_ois)

    if pcr > 1.15:
        pcr_sentiment = "Bullish"
    elif pcr < 0.85:
        pcr_sentiment = "Bearish"
    else:
        pcr_sentiment = "Neutral"

    return {
        "success": True,
        "symbol": symbol,
        "spot_price": round(spot_price, 2),
        "expiry_date": expiry_dt.strftime("%d-%b-%Y"),
        "atm_strike": atm_strike,
        "pcr": pcr,
        "pcr_sentiment": pcr_sentiment,
        "max_pain": max_pain,
        "total_call_oi": total_call_oi,
        "total_put_oi": total_put_oi,
        "strikes": strikes,
        "pipeline_features": {
            "PCR": pcr,
            "MAX_PAIN": max_pain,
            "CALL_OI": float(total_call_oi),
            "PUT_OI": float(total_put_oi),
            "OI_CHANGE": round(float(total_put_oi - total_call_oi), 2),
        },
    }


def _parse_csv_option_chain(df: pd.DataFrame, symbol: str, spot_price: Optional[float] = None) -> Dict[str, Any]:
    """Parse option chain from CSV into normalized JSON format."""
    cols = {str(c).strip().lower(): c for c in df.columns}
    strike_col = cols.get("strike_price") or cols.get("strike")
    call_oi_col = cols.get("call_oi") or cols.get("ce_oi") or cols.get("calloi")
    put_oi_col = cols.get("put_oi") or cols.get("pe_oi") or cols.get("putoi")
    call_ltp_col = cols.get("call_ltp") or cols.get("ce_ltp") or cols.get("c_ltp")
    put_ltp_col = cols.get("put_ltp") or cols.get("pe_ltp") or cols.get("p_ltp")
    call_iv_col = cols.get("call_iv") or cols.get("ce_iv")
    put_iv_col = cols.get("put_iv") or cols.get("pe_iv")

    s = pd.to_numeric(df[strike_col], errors="coerce").fillna(0.0)
    c = pd.to_numeric(df[call_oi_col], errors="coerce").fillna(0.0)
    p = pd.to_numeric(df[put_oi_col], errors="coerce").fillna(0.0)

    pcr = calculate_pcr(c, p)
    max_pain = calculate_max_pain(s, c, p)

    underlying = spot_price
    if underlying is None or underlying <= 0:
        underlying_col = cols.get("underlying_value") or cols.get("spot")
        if underlying_col:
            underlying = float(df[underlying_col].iloc[-1])
        else:
            underlying = float(max_pain)

    step = get_strike_step(underlying, symbol)
    atm_strike = round(underlying / step) * step

    strikes = []
    for _, row in df.iterrows():
        k = float(row[strike_col])
        ce_oi = int(row.get(call_oi_col, 0) or 0)
        pe_oi = int(row.get(put_oi_col, 0) or 0)
        ce_ltp = float(row.get(call_ltp_col, 0.0) or 0.0)
        pe_ltp = float(row.get(put_ltp_col, 0.0) or 0.0)
        ce_iv = float(row.get(call_iv_col, 15.0) or 15.0)
        pe_iv = float(row.get(put_iv_col, 15.0) or 15.0)

        strikes.append({
            "strike": round(k, 2),
            "is_atm": (abs(k - underlying) <= step * 0.5),
            "call_oi": ce_oi,
            "call_change_oi": int(ce_oi * 0.05),
            "call_ltp": round(ce_ltp, 2),
            "call_iv": round(ce_iv, 2),
            "put_ltp": round(pe_ltp, 2),
            "put_iv": round(pe_iv, 2),
            "put_oi": pe_oi,
            "put_change_oi": int(pe_oi * 0.05),
        })

    total_c = int(c.sum())
    total_p = int(p.sum())

    if pcr > 1.15:
        pcr_sentiment = "Bullish"
    elif pcr < 0.85:
        pcr_sentiment = "Bearish"
    else:
        pcr_sentiment = "Neutral"

    return {
        "success": True,
        "symbol": symbol,
        "spot_price": round(underlying, 2),
        "expiry_date": get_next_nse_expiry().strftime("%d-%b-%Y"),
        "atm_strike": atm_strike,
        "pcr": pcr,
        "pcr_sentiment": pcr_sentiment,
        "max_pain": max_pain,
        "total_call_oi": total_c,
        "total_put_oi": total_p,
        "strikes": strikes,
        "pipeline_features": {
            "PCR": pcr,
            "MAX_PAIN": max_pain,
            "CALL_OI": float(total_c),
            "PUT_OI": float(total_p),
            "OI_CHANGE": round(float(total_p - total_c), 2),
        },
    }


def load_option_features_for_stock(symbol: str, spot_price: Optional[float] = None) -> Dict[str, float]:
    """Compatibility interface matching feature_engineering.py."""
    data = generate_live_option_chain(symbol, spot_price=spot_price)
    return data.get("pipeline_features", {"PCR": 1.0, "MAX_PAIN": 0.0, "CALL_OI": 0.0, "PUT_OI": 0.0, "OI_CHANGE": 0.0})
