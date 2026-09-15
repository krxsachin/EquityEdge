import { Injectable, inject } from '@angular/core';
import { Observable, map } from 'rxjs';

import { ApiClient } from './api-client';
import {
  GroupedRecommendations,
  MarketStock,
  OptionChainData,
  PortfolioSummaryResponse,
  PredictionResult,
} from './models';

@Injectable({ providedIn: 'root' })
export class MarketApi {
  private readonly client = inject(ApiClient);

  getStocks(search: string = ''): Observable<MarketStock[]> {
    const params = search.trim() ? { search: search.trim() } : undefined;
    return this.client.get<any[]>('/market/stocks/', params).pipe(
      map((response) => {
        const list = Array.isArray(response) ? response : (response as any)?.results || [];
        return list.map((item: any) => ({
          symbol: item.symbol,
          name: item.name,
          price: Number(item.current_price || item.price) || 0,
          change: Number(item.change_percent || item.change) || 0,
          sector: item.sector || '',
          exchange: item.exchange || (item.symbol.endsWith('.BO') ? 'BSE' : 'NSE'),
          recommendation: item.recommendation || 'Hold',
          volume: item.volume_display || String(item.volume || 0),
          status: item.status || 'Active',
        }));
      })
    );
  }

  getRecommendations(): Observable<GroupedRecommendations> {
    return this.client.get<any>('/market/stocks/recommendations/').pipe(
      map((res) => ({
        Buy: (res.Buy || []).map(this.mapStock),
        Hold: (res.Hold || []).map(this.mapStock),
        Sell: (res.Sell || []).map(this.mapStock),
      }))
    );
  }

  predictStock(symbol: string, period: string = '6mo'): Observable<PredictionResult> {
    const normalized = symbol.trim().toUpperCase();
    return this.client.get<PredictionResult>(`/market/stocks/${encodeURIComponent(normalized)}/predict/`, { period });
  }

  createStock(data: {
    symbol: string;
    name: string;
    sector?: string;
    exchange?: string;
    current_price?: number;
    change_percent?: number;
    volume?: number;
    status?: string;
  }): Observable<MarketStock> {
    return this.client.post<any>('/market/stocks/', data).pipe(map((item: any) => this.mapStock(item)));
  }

  updateStock(symbol: string, data: Partial<MarketStock>): Observable<MarketStock> {
    const normalized = symbol.trim().toUpperCase();
    const payload: any = { ...data };
    if (data.price !== undefined) payload.current_price = data.price;
    if (data.change !== undefined) payload.change_percent = data.change;
    return this.client.patch<any>(`/market/stocks/${encodeURIComponent(normalized)}/`, payload).pipe(
      map((item: any) => this.mapStock(item))
    );
  }

  getOptionChain(symbol: string): Observable<OptionChainData> {
    const normalized = symbol.trim().toUpperCase();
    return this.client.get<OptionChainData>(`/market/stocks/${encodeURIComponent(normalized)}/option-chain/`);
  }

  getPortfolioSummary(customerId?: string): Observable<PortfolioSummaryResponse> {
    const params = customerId ? { customer_id: customerId } : undefined;
    return this.client.get<PortfolioSummaryResponse>('/market/portfolio/summary/', params).pipe(
      map((res: any) => ({
        customer: res.customer || { id: '1', name: 'Customer User', email: 'customer@example.com' },
        holdings: (res.holdings || []).map((h: any) => ({
          symbol: h.symbol,
          name: h.name,
          shares: Number(h.shares) || 0,
          avgPrice: Number(h.avgPrice) || 0,
          currentPrice: Number(h.currentPrice) || 0,
          allocation: Number(h.allocation) || 0,
          exchange: h.exchange || (h.symbol?.endsWith('.BO') ? 'BSE' : 'NSE'),
        })),
        totalValue: Number(res.totalValue) || 0,
        totalCost: Number(res.totalCost) || 0,
        totalPnl: Number(res.totalPnl) || 0,
        pnlPercent: Number(res.pnlPercent) || 0,
        segments: res.segments || [],
      }))
    );
  }

  addHolding(data: { symbol: string; name?: string; shares: number; avg_price: number }): Observable<PortfolioSummaryResponse> {
    return this.client.post<any>('/market/portfolio/add_holding/', data).pipe(
      map((res: any) => ({
        customer: res.customer || { id: '1', name: 'Customer User', email: 'customer@example.com' },
        holdings: (res.holdings || []).map((h: any) => ({
          symbol: h.symbol,
          name: h.name,
          shares: Number(h.shares) || 0,
          avgPrice: Number(h.avgPrice) || 0,
          currentPrice: Number(h.currentPrice) || 0,
          allocation: Number(h.allocation) || 0,
          exchange: h.exchange || (h.symbol?.endsWith('.BO') ? 'BSE' : 'NSE'),
        })),
        totalValue: Number(res.totalValue) || 0,
        totalCost: Number(res.totalCost) || 0,
        totalPnl: Number(res.totalPnl) || 0,
        pnlPercent: Number(res.pnlPercent) || 0,
        segments: res.segments || [],
      }))
    );
  }

  getTopMovers(): Observable<{ gainers: MarketStock[]; losers: MarketStock[] }> {
    return this.client.get<any>('/market/stocks/top-movers/').pipe(
      map((res: any) => ({
        gainers: (res?.gainers || []).map((s: any) => this.mapStock(s)),
        losers: (res?.losers || []).map((s: any) => this.mapStock(s)),
      }))
    );
  }

  updateHolding(data: { symbol: string; shares: number; avg_price?: number }): Observable<PortfolioSummaryResponse> {
    return this.client.post<any>('/market/portfolio/update_holding/', data).pipe(
      map((res: any) => ({
        customer: res.customer || { id: '1', name: 'Customer User', email: 'customer@example.com' },
        holdings: (res.holdings || []).map((h: any) => ({
          symbol: h.symbol,
          name: h.name,
          shares: Number(h.shares) || 0,
          avgPrice: Number(h.avgPrice) || 0,
          currentPrice: Number(h.currentPrice) || 0,
          allocation: Number(h.allocation) || 0,
          exchange: h.exchange || (h.symbol?.endsWith('.BO') ? 'BSE' : 'NSE'),
        })),
        totalValue: Number(res.totalValue) || 0,
        totalCost: Number(res.totalCost) || 0,
        totalPnl: Number(res.totalPnl) || 0,
        pnlPercent: Number(res.pnlPercent) || 0,
        segments: res.segments || [],
      }))
    );
  }

  removeHolding(symbol: string): Observable<PortfolioSummaryResponse> {
    return this.client.post<any>('/market/portfolio/remove_holding/', { symbol }).pipe(
      map((res: any) => ({
        customer: res.customer || { id: '1', name: 'Customer User', email: 'customer@example.com' },
        holdings: (res.holdings || []).map((h: any) => ({
          symbol: h.symbol,
          name: h.name,
          shares: Number(h.shares) || 0,
          avgPrice: Number(h.avgPrice) || 0,
          currentPrice: Number(h.currentPrice) || 0,
          allocation: Number(h.allocation) || 0,
          exchange: h.exchange || (h.symbol?.endsWith('.BO') ? 'BSE' : 'NSE'),
        })),
        totalValue: Number(res.totalValue) || 0,
        totalCost: Number(res.totalCost) || 0,
        totalPnl: Number(res.totalPnl) || 0,
        pnlPercent: Number(res.pnlPercent) || 0,
        segments: res.segments || [],
      }))
    );
  }

  private mapStock(item: any): MarketStock {
    return {
      symbol: item.symbol,
      name: item.name,
      price: Number(item.current_price || item.price) || 0,
      change: Number(item.change_percent || item.change) || 0,
      sector: item.sector || '',
      exchange: item.exchange || (item.symbol?.endsWith('.BO') ? 'BSE' : 'NSE'),
      recommendation: item.recommendation || 'Hold',
      volume: item.volume_display || String(item.volume || 0),
      status: item.status || 'Active',
    };
  }
}
