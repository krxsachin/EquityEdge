import os
import logging
from pathlib import Path
import numpy as np
import pandas as pd

try:
    from config import (
        DATA_RAW,
        DATA_PROCESSED,
        CUTOFF_DATE,
        DATA_RAW_NSE,
        DATA_RAW_BSE,
        DATA_RAW_INDICES,
    )
except ImportError:
    import importlib.util
    _cfg_path = Path(__file__).resolve().parent / "config.py"
    _spec = importlib.util.spec_from_file_location("ml_config", _cfg_path)
    _ml_cfg = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_ml_cfg)
    DATA_RAW = _ml_cfg.DATA_RAW
    DATA_PROCESSED = _ml_cfg.DATA_PROCESSED
    CUTOFF_DATE = _ml_cfg.CUTOFF_DATE
    DATA_RAW_NSE = _ml_cfg.DATA_RAW_NSE
    DATA_RAW_BSE = _ml_cfg.DATA_RAW_BSE
    DATA_RAW_INDICES = _ml_cfg.DATA_RAW_INDICES
from indicators import add_all_indicators
from option_chain import load_option_features_for_stock
from sentiment import load_news_sentiment_dataset, extract_stock_sentiment

LOGGER = logging.getLogger(__name__)


def clean_dataframe(df):
    result = df.copy()
    if isinstance(result.columns, pd.MultiIndex):
        result.columns = result.columns.get_level_values(0)
    result.columns = [str(c).strip() for c in result.columns]

    if 'Date' not in result.columns:
        result = result.reset_index()
        first_col = result.columns[0]
        if 'date' in str(first_col).lower():
            result = result.rename(columns={first_col: 'Date'})

    required = ['Date', 'Open', 'High', 'Low', 'Close', 'Volume']
    missing = [c for c in required if c not in result.columns]
    if missing:
        raise ValueError(f'Missing required columns: {missing}')

    result = result[required].copy()
    result['Date'] = pd.to_datetime(result['Date'], errors='coerce', utc=True)
    result['Date'] = result['Date'].dt.tz_convert(None).dt.normalize()

    for col in ['Open', 'High', 'Low', 'Close', 'Volume']:
        result[col] = pd.to_numeric(result[col], errors='coerce')

    result = result.dropna(subset=['Date', 'Close'])
    result = result.drop_duplicates(subset=['Date'], keep='last')
    result = result.sort_values('Date').reset_index(drop=True)

    # Filter to strict 2-year scope
    cutoff = pd.to_datetime(CUTOFF_DATE)
    result = result[result['Date'] >= cutoff]
    result = result[(result['Close'] > 0) & (result['Volume'] >= 0)]
    return result.reset_index(drop=True)


def load_indices():
    index_files = {
        'NIFTY50': ['NSEI.csv', 'NIFTY50.csv'],
        'SENSEX': ['BSESN.csv', 'SENSEX.csv'],
        'BANKNIFTY': ['NSEBANK.csv', 'BANKNIFTY.csv'],
        'INDIA_VIX': ['INDIAVIX.csv', 'INDIA_VIX.csv'],
    }
    index_data = None
    for col_name, filenames in index_files.items():
        for fn in filenames:
            p = DATA_RAW_INDICES / fn
            if p.exists():
                try:
                    df = clean_dataframe(pd.read_csv(p))[['Date', 'Close']].rename(columns={'Close': col_name})
                    index_data = df if index_data is None else index_data.merge(df, on='Date', how='outer')
                    break
                except Exception:
                    pass

    if index_data is not None:
        index_data = index_data.sort_values('Date').ffill().bfill().reset_index(drop=True)
    return index_data


def create_features(df, symbol="STOCK", index_df=None, news_df=None):
    if len(df) < 55:
        return None

    # Price action features
    df['Daily_Return'] = df['Close'].pct_change()
    df['Log_Return'] = np.log(df['Close'] / df['Close'].shift(1))
    df['High_Low'] = df['High'] - df['Low']
    df['Open_Close'] = df['Open'] - df['Close']
    df['Body_Size'] = (df['Close'] - df['Open']).abs()

    # Technical indicators
    df = add_all_indicators(df)

    # Rolling statistics
    df['Rolling_Mean10'] = df['Close'].rolling(10).mean()
    df['Rolling_STD10'] = df['Close'].rolling(10).std()
    df['Rolling_Max20'] = df['Close'].rolling(20).max()
    df['Rolling_Min20'] = df['Close'].rolling(20).min()

    # Price Lags
    for lag in range(1, 11):
        df[f'Close_Lag_{lag}'] = df['Close'].shift(lag)

    # Calendar features
    df['Year'] = df['Date'].dt.year
    df['Month'] = df['Date'].dt.month
    df['Weekday'] = df['Date'].dt.weekday
    df['Quarter'] = df['Date'].dt.quarter

    # Cyclical Calendar features (continuous periodic signals for neural net)
    df['Sin_Month'] = np.sin(2.0 * np.pi * df['Date'].dt.month / 12.0)
    df['Cos_Month'] = np.cos(2.0 * np.pi * df['Date'].dt.month / 12.0)
    df['Sin_Weekday'] = np.sin(2.0 * np.pi * df['Date'].dt.weekday / 5.0)
    df['Cos_Weekday'] = np.cos(2.0 * np.pi * df['Date'].dt.weekday / 5.0)

    # Merge Market Indices
    if index_df is None or (isinstance(index_df, pd.DataFrame) and index_df.empty):
        try:
            index_df = load_indices()
        except Exception:
            index_df = None

    index_baselines = {
        'NIFTY50': 24000.0,
        'SENSEX': 80000.0,
        'BANKNIFTY': 51000.0,
        'INDIA_VIX': 14.0,
    }

    if index_df is not None and isinstance(index_df, pd.DataFrame) and not index_df.empty:
        df = df.merge(index_df, on='Date', how='left')
        for c, baseline in index_baselines.items():
            if c in df.columns:
                df[c] = df[c].ffill().bfill().fillna(baseline)
            else:
                df[c] = baseline
    else:
        for c, baseline in index_baselines.items():
            df[c] = baseline

    # Market Relative Alpha (Stock daily return minus benchmark NIFTY return)
    if 'NIFTY50' in df.columns and df['NIFTY50'].nunique() > 1:
        nifty_ret = df['NIFTY50'].pct_change().fillna(0.0)
        df['Excess_Return_Nifty'] = df['Daily_Return'] - nifty_ret
    else:
        df['Excess_Return_Nifty'] = 0.0

    # Option chain features
    opt_feats = load_option_features_for_stock(symbol)
    for k, v in opt_feats.items():
        df[k] = v

    # News sentiment features
    sent_feats = extract_stock_sentiment(symbol, news_df)
    for k, v in sent_feats.items():
        df[k] = v

    df['Symbol'] = symbol
    df = df.replace([np.inf, -np.inf], np.nan).dropna().reset_index(drop=True)
    return df


def run():
    DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
    index_df = load_indices()
    news_df = load_news_sentiment_dataset()

    frames = []
    combined_raw = []

    # Process NSE stocks
    for path in sorted(DATA_RAW_NSE.glob('*.csv')):
        if '_NS' not in path.stem and (DATA_RAW_NSE / f'{path.stem}_NS.csv').exists():
            continue
        try:
            raw_df = clean_dataframe(pd.read_csv(path))
            if len(raw_df) < 55:
                continue
            symbol = path.stem
            raw_df['Symbol'] = symbol
            combined_raw.append(raw_df)

            feat_df = create_features(raw_df.copy(), symbol, index_df, news_df)
            if feat_df is not None and len(feat_df) > 0:
                frames.append(feat_df)
        except Exception as e:
            LOGGER.warning('Skipped %s: %s', path.name, e)

    # Process BSE stocks
    for path in sorted(DATA_RAW_BSE.glob('*.csv')):
        if not path.name.endswith('_BO.csv'):
            continue
        try:
            raw_df = clean_dataframe(pd.read_csv(path))
            if len(raw_df) < 55:
                continue
            symbol = path.stem
            raw_df['Symbol'] = symbol
            combined_raw.append(raw_df)

            feat_df = create_features(raw_df.copy(), symbol, index_df, news_df)
            if feat_df is not None and len(feat_df) > 0:
                frames.append(feat_df)
        except Exception as e:
            LOGGER.warning('Skipped %s: %s', path.name, e)

    if not frames:
        raise RuntimeError('No valid stock datasets could be processed.')

    # Save combined stock data
    combined_df = pd.concat(combined_raw, ignore_index=True)
    if index_df is not None:
        combined_df = combined_df.merge(index_df, on='Date', how='left')
    combined_path = DATA_PROCESSED / 'combined_stock_data.csv'
    combined_df.to_csv(combined_path, index=False)
    print(f'Saved {combined_path} | Shape: {combined_df.shape}')

    # Save feature dataset
    final_df = pd.concat(frames, ignore_index=True)
    feat_path = DATA_PROCESSED / 'feature_dataset.csv'
    final_df.to_csv(feat_path, index=False)
    print(f'Saved {feat_path} | Shape: {final_df.shape} | Features: {len(final_df.columns)}')
    return final_df


if __name__ == '__main__':
    run()
