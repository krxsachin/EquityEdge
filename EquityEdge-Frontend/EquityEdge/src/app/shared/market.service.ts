import { Injectable, inject } from '@angular/core';
import { Observable, of, catchError } from 'rxjs';

import { MarketStock } from '../auth/auth';
import { SEARCH_STOCKS } from '../auth/demo-data';
import { MarketApi } from '../core/api';

import type {
  OptionStrike,
  OptionChainData,
  FuturePredictionDay,
  PredictionResult,
  GroupedRecommendations,
} from '../core/api';

export type {
  OptionStrike,
  OptionChainData,
  FuturePredictionDay,
  PredictionResult,
  GroupedRecommendations,
};

@Injectable({ providedIn: 'root' })
export class MarketService {
  private readonly marketApi = inject(MarketApi);

  getStocks(search: string = ''): Observable<MarketStock[]> {
    return this.marketApi.getStocks(search).pipe(
      catchError(() => {
        const filtered = search.trim()
          ? SEARCH_STOCKS.filter((s) => s.symbol.toLowerCase().includes(search.toLowerCase()) || s.name.toLowerCase().includes(search.toLowerCase()))
          : SEARCH_STOCKS;
        return of(filtered);
      })
    );
  }

  getRecommendations(): Observable<GroupedRecommendations> {
    return this.marketApi.getRecommendations().pipe(
      catchError(() => {
        return of({
          Buy: SEARCH_STOCKS.filter((s) => s.recommendation === 'Buy'),
          Hold: SEARCH_STOCKS.filter((s) => s.recommendation === 'Hold'),
          Sell: SEARCH_STOCKS.filter((s) => s.recommendation === 'Sell'),
        });
      })
    );
  }

  predictStock(symbol: string, period: string = '6mo'): Observable<PredictionResult> {
    const normalized = symbol.trim().toUpperCase();
    return this.marketApi.predictStock(normalized, period).pipe(
      catchError((err) => {
        return of({
          success: false,
          symbol: normalized,
          error: err?.error?.error || err?.message || 'Prediction service temporarily unavailable.',
        });
      })
    );
  }

  getOptionChain(symbol: string): Observable<OptionChainData> {
    const normalized = symbol.trim().toUpperCase();
    return this.marketApi.getOptionChain(normalized).pipe(
      catchError(() => {
        return of(this.generateDemoOptionChain(normalized));
      })
    );
  }

  private generateDemoOptionChain(symbol: string): OptionChainData {
    const matched = SEARCH_STOCKS.find((s) => s.symbol.toUpperCase() === symbol) || SEARCH_STOCKS[0];
    const spot = matched.price || 1200;
    const step = spot < 500 ? 10 : spot < 1500 ? 20 : 50;
    const atm = Math.round(spot / step) * step;
    const strikes: OptionStrike[] = [];
    let callSum = 0;
    let putSum = 0;

    for (let i = -7; i <= 7; i++) {
      const k = atm + i * step;
      const isAtm = k === atm;
      const dist = (k - spot) / spot;
      const ceOi = Math.round(Math.max(1000, 80000 * Math.exp(-0.5 * Math.pow((dist - 0.02) / 0.05, 2))));
      const peOi = Math.round(Math.max(1000, 80000 * Math.exp(-0.5 * Math.pow((dist + 0.02) / 0.05, 2))));
      callSum += ceOi;
      putSum += peOi;

      strikes.push({
        strike: k,
        is_atm: isAtm,
        call_oi: ceOi,
        call_change_oi: Math.round(ceOi * 0.05),
        call_ltp: Math.max(1.0, Math.round((spot - k > 0 ? spot - k + 15 : Math.max(2, 35 - Math.abs(k - spot) * 0.2)) * 10) / 10),
        call_iv: 14.5,
        put_ltp: Math.max(1.0, Math.round((k - spot > 0 ? k - spot + 15 : Math.max(2, 35 - Math.abs(k - spot) * 0.2)) * 10) / 10),
        put_iv: 15.2,
        put_oi: peOi,
        put_change_oi: Math.round(peOi * 0.05),
      });
    }

    const pcr = Math.round((putSum / Math.max(callSum, 1)) * 100) / 100;
    return {
      success: true,
      symbol,
      spot_price: spot,
      expiry_date: 'NSE Nearest Expiry',
      atm_strike: atm,
      pcr,
      pcr_sentiment: pcr > 1.15 ? 'Bullish' : pcr < 0.85 ? 'Bearish' : 'Neutral',
      max_pain: atm,
      total_call_oi: callSum,
      total_put_oi: putSum,
      strikes,
    };
  }

  private mapStock(item: any): MarketStock {
    return {
      symbol: item.symbol,
      name: item.name,
      price: Number(item.current_price) || 0,
      change: Number(item.change_percent) || 0,
      sector: item.sector || '',
      exchange: item.exchange || (item.symbol.endsWith('.BO') ? 'BSE' : 'NSE'),
      recommendation: item.recommendation || 'Hold',
      volume: item.volume_display || String(item.volume || 0),
      status: item.status || 'Active',
    };
  }
}
