"""Reusable technical-indicator helpers for price data.

The functions intentionally use pandas and NumPy directly rather than relying
on a particular version of a third-party technical-analysis package.  This
makes the feature schema stable in local development and Google Colab.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


PRICE_COLUMNS = ("High", "Low", "Close")


def _require_columns(frame: pd.DataFrame, columns: tuple[str, ...]) -> None:
    """Raise a clear error when an indicator's source data is unavailable."""

    missing = [column for column in columns if column not in frame.columns]
    if missing:
        raise ValueError(f"Missing required columns for indicators: {missing}")


def sma(close: pd.Series, window: int) -> pd.Series:
    """Simple moving average with a full-window warm-up period."""

    return close.rolling(window=window, min_periods=window).mean()


def ema(close: pd.Series, window: int) -> pd.Series:
    """Exponential moving average with a full-window warm-up period."""

    return close.ewm(span=window, adjust=False, min_periods=window).mean()


def rsi(close: pd.Series, window: int = 14) -> pd.Series:
    """Wilder-style Relative Strength Index."""

    change = close.diff()
    gains = change.clip(lower=0.0)
    losses = -change.clip(upper=0.0)
    average_gain = gains.ewm(alpha=1 / window, adjust=False, min_periods=window).mean()
    average_loss = losses.ewm(alpha=1 / window, adjust=False, min_periods=window).mean()

    relative_strength = average_gain.div(average_loss.replace(0.0, np.nan))
    result = 100.0 - (100.0 / (1.0 + relative_strength))

    # A run with no losses is conventionally interpreted as RSI=100; a flat
    # run has neither gains nor losses and is neutral rather than infinite.
    result = result.mask((average_loss == 0) & (average_gain > 0), 100.0)
    result = result.mask((average_loss == 0) & (average_gain == 0), 50.0)
    return result


def macd(
    close: pd.Series,
    fast_window: int = 12,
    slow_window: int = 26,
    signal_window: int = 9,
) -> pd.DataFrame:
    """Return MACD, signal line, and histogram in a named dataframe."""

    fast = close.ewm(span=fast_window, adjust=False, min_periods=fast_window).mean()
    slow = close.ewm(span=slow_window, adjust=False, min_periods=slow_window).mean()
    line = fast - slow
    signal = line.ewm(
        span=signal_window, adjust=False, min_periods=signal_window
    ).mean()
    return pd.DataFrame(
        {
            "MACD": line,
            "MACD_SIGNAL": signal,
            "MACD_HIST": line - signal,
        },
        index=close.index,
    )


def bollinger_bands(
    close: pd.Series, window: int = 20, standard_deviations: float = 2.0
) -> pd.DataFrame:
    """Return standard Bollinger Bands and their absolute width."""

    middle = sma(close, window)
    deviation = close.rolling(window=window, min_periods=window).std(ddof=0)
    upper = middle + standard_deviations * deviation
    lower = middle - standard_deviations * deviation
    return pd.DataFrame(
        {
            "BB_UPPER": upper,
            "BB_MIDDLE": middle,
            "BB_LOWER": lower,
            "BB_WIDTH": upper - lower,
        },
        index=close.index,
    )


def atr(
    high: pd.Series, low: pd.Series, close: pd.Series, window: int = 14
) -> pd.Series:
    """Average True Range using Wilder's smoothing."""

    previous_close = close.shift(1)
    true_range = pd.concat(
        [
            high - low,
            (high - previous_close).abs(),
            (low - previous_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    return true_range.ewm(alpha=1 / window, adjust=False, min_periods=window).mean()


def natr(
    high: pd.Series, low: pd.Series, close: pd.Series, window: int = 14
) -> pd.Series:
    """Normalized Average True Range: percentage volatility relative to price."""

    atr_series = atr(high, low, close, window=window)
    return (atr_series / close.replace(0.0, np.nan)) * 100.0


def stochastic_oscillator(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    window: int = 14,
    smooth_window: int = 3,
) -> pd.DataFrame:
    """Stochastic Oscillator %K and %D lines."""

    lowest_low = low.rolling(window=window, min_periods=window).min()
    highest_high = high.rolling(window=window, min_periods=window).max()
    range_hl = (highest_high - lowest_low).replace(0.0, np.nan)
    fast_k = ((close - lowest_low) / range_hl) * 100.0
    slow_d = fast_k.rolling(window=smooth_window, min_periods=smooth_window).mean()
    return pd.DataFrame({"STOCH_K": fast_k, "STOCH_D": slow_d}, index=close.index)


def williams_r(
    high: pd.Series, low: pd.Series, close: pd.Series, window: int = 14
) -> pd.Series:
    """Williams %R momentum indicator."""

    lowest_low = low.rolling(window=window, min_periods=window).min()
    highest_high = high.rolling(window=window, min_periods=window).max()
    range_hl = (highest_high - lowest_low).replace(0.0, np.nan)
    return ((highest_high - close) / range_hl) * -100.0


def cci(
    high: pd.Series, low: pd.Series, close: pd.Series, window: int = 20
) -> pd.Series:
    """Commodity Channel Index measuring deviation from rolling mean price."""

    typical_price = (high + low + close) / 3.0
    sma_tp = typical_price.rolling(window=window, min_periods=window).mean()
    mean_deviation = (
        typical_price.rolling(window=window, min_periods=window)
        .apply(lambda x: np.mean(np.abs(x - np.mean(x))), raw=True)
        .replace(0.0, np.nan)
    )
    return (typical_price - sma_tp) / (0.015 * mean_deviation)


def chaikin_money_flow(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    window: int = 20,
) -> pd.Series:
    """Chaikin Money Flow measuring institutional volume accumulation/distribution."""

    range_hl = (high - low).replace(0.0, np.nan)
    multiplier = ((close - low) - (high - close)) / range_hl
    mf_volume = multiplier * volume
    vol_sum = volume.rolling(window=window, min_periods=window).sum().replace(0.0, np.nan)
    return mf_volume.rolling(window=window, min_periods=window).sum() / vol_sum


def historical_volatility(close: pd.Series, window: int = 20) -> pd.Series:
    """Annualized historical realized volatility percentage."""

    log_returns = np.log(close / close.shift(1))
    return log_returns.rolling(window=window, min_periods=window).std() * np.sqrt(252.0) * 100.0


def rate_of_change(close: pd.Series, window: int) -> pd.Series:
    """Rate of Change (momentum percentage) over *window* periods."""

    lagged = close.shift(window).replace(0.0, np.nan)
    return ((close - lagged) / lagged) * 100.0


def volume_sma20(volume: pd.Series) -> pd.Series:
    """20-session simple moving average of volume."""

    return sma(volume, 20)


def volume_change(volume: pd.Series) -> pd.Series:
    """Session-over-session percentage change in traded volume."""

    return volume.pct_change(fill_method=None)


def add_all_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy of *df* enriched with the project's technical features.

    Expected columns are ``High``, ``Low``, ``Close``, and ``Volume``.  If a
    ``Date`` column is present, observations are sorted chronologically before
    calculating rolling features.  Warm-up rows deliberately retain ``NaN``
    values; the batch feature pipeline removes them after all features exist,
    while live prediction can keep the most recent complete observation.
    """

    _require_columns(df, PRICE_COLUMNS + ("Volume",))
    result = df.copy()
    if "Date" in result.columns:
        result = result.sort_values("Date", kind="stable").reset_index(drop=True)

    for window in (5, 10, 20, 50):
        result[f"SMA{window}"] = sma(result["Close"], window)
        result[f"EMA{window}"] = ema(result["Close"], window)

    result["RSI7"] = rsi(result["Close"], 7)
    result["RSI14"] = rsi(result["Close"], 14)

    macd_values = macd(result["Close"])
    result[macd_values.columns] = macd_values

    bands = bollinger_bands(result["Close"])
    result[bands.columns] = bands

    result["ATR"] = atr(result["High"], result["Low"], result["Close"])
    result["NATR"] = natr(result["High"], result["Low"], result["Close"])

    stoch = stochastic_oscillator(result["High"], result["Low"], result["Close"])
    result[stoch.columns] = stoch

    result["WILLR"] = williams_r(result["High"], result["Low"], result["Close"])
    result["CCI"] = cci(result["High"], result["Low"], result["Close"])
    result["CMF"] = chaikin_money_flow(result["High"], result["Low"], result["Close"], result["Volume"])
    result["HV20"] = historical_volatility(result["Close"], 20)

    result["ROC5"] = rate_of_change(result["Close"], 5)
    result["ROC10"] = rate_of_change(result["Close"], 10)
    result["ROC21"] = rate_of_change(result["Close"], 21)

    result["Volume_SMA20"] = volume_sma20(result["Volume"])
    result["Volume_Change"] = volume_change(result["Volume"])
    return result
