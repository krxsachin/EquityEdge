import logging, re
import numpy as np
import pandas as pd
from pathlib import Path

LOGGER = logging.getLogger(__name__)

BULLISH = {'surge':0.8, 'rally':0.8, 'gain':0.6, 'profit':0.7, 'jump':0.7, 'growth':0.6, 'beat':0.7, 'record':0.6, 'high':0.5, 'dividend':0.5, 'expansion':0.6, 'outperform':0.8, 'upgrade':0.8, 'bullish':0.9, 'acquisition':0.5, 'deal':0.5, 'soar':0.8, 'positive':0.6, 'boost':0.6}
BEARISH = {'drop':-0.7, 'fall':-0.7, 'plunge':-0.9, 'loss':-0.8, 'slump':-0.8, 'decline':-0.6, 'miss':-0.7, 'probe':-0.7, 'penalty':-0.7, 'debt':-0.5, 'headwind':-0.6, 'cut':-0.6, 'downgrade':-0.8, 'bearish':-0.9, 'selloff':-0.8, 'negative':-0.6, 'fraud':-1.0, 'default':-0.9}

def score_text_sentiment(text):
    if not isinstance(text, str) or not text.strip():
        return 0.0
    words = re.findall(r'\b[a-zA-Z]+\b', text.lower())
    if not words:
        return 0.0
    score, matched = 0.0, 0
    for w in words:
        if w in BULLISH:
            score += BULLISH[w]
            matched += 1
        elif w in BEARISH:
            score += BEARISH[w]
            matched += 1
    return max(-1.0, min(1.0, round(score / matched, 4))) if matched > 0 else 0.0

def load_news_sentiment_dataset(news_dir=None):
    if news_dir is None:
        try:
            from config import DATA_RAW_NEWS
            news_dir = DATA_RAW_NEWS
        except ImportError:
            news_dir = Path(__file__).resolve().parent / "data" / "raw" / "news"
    news_dir = Path(news_dir)
    for name in ['news_sentiment.csv', 'headlines.csv']:
        p = news_dir / name
        if p.exists():
            try:
                df = pd.read_csv(p)
                if 'Date' in df.columns:
                    df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
                    if 'Sentiment_Score' not in df.columns and 'Headline' in df.columns:
                        df['Sentiment_Score'] = df['Headline'].apply(score_text_sentiment)
                    return df.dropna(subset=['Date'])
            except Exception as e:
                LOGGER.warning('Failed reading news %s: %s', p, e)
    return pd.DataFrame(columns=['Date', 'Symbol', 'Sentiment_Score'])

def extract_stock_sentiment(symbol, news_df=None):
    if news_df is None or news_df.empty or 'Symbol' not in news_df.columns:
        return {'SENTIMENT_SCORE': 0.0, 'POSITIVE_NEWS': 0.0, 'NEGATIVE_NEWS': 0.0}
    clean_sym = symbol.replace('.NS', '').replace('.BO', '').replace('^', '')
    mask = news_df['Symbol'].str.contains(clean_sym, case=False, na=False)
    matched = news_df[mask]
    if matched.empty or 'Sentiment_Score' not in matched.columns:
        return {'SENTIMENT_SCORE': 0.0, 'POSITIVE_NEWS': 0.0, 'NEGATIVE_NEWS': 0.0}
    scores = matched['Sentiment_Score'].values
    return {
        'SENTIMENT_SCORE': round(float(np.mean(scores)), 4),
        'POSITIVE_NEWS': float(np.sum(scores > 0.05)),
        'NEGATIVE_NEWS': float(np.sum(scores < -0.05))
    }
