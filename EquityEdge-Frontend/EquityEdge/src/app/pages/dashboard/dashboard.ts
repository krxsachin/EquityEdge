import { CommonModule } from '@angular/common';
import { Component, computed, inject, OnInit, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { AuthService } from '../../auth/auth-module';
import { MARKET_TREND, RECENT_STOCKS } from '../../auth/demo-data';
import { UserRole } from '../../auth/auth';
import { DashboardApi, MarketStock, SummaryCard, TrendPoint } from '../../core/api';
import { MarketService, PredictionResult } from '../../shared/market.service';
import { ScrollableTickerDirective } from '../../shared/scrollable-ticker.directive';
import { StatCardComponent } from '../../shared/stat-card/stat-card';
import { StockTrendChartComponent } from '../../shared/stock-chart/stock-chart';
import { TrendChartComponent } from '../../shared/trend-chart/trend-chart';

@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [CommonModule, RouterLink, StatCardComponent, TrendChartComponent, StockTrendChartComponent, ScrollableTickerDirective],
  templateUrl: './dashboard.html',
  styleUrls: ['./dashboard.css'],
})
export class DashboardComponent implements OnInit {
  readonly auth = inject(AuthService);
  private readonly dashboardApi = inject(DashboardApi);
  private readonly marketService = inject(MarketService);

  readonly apiCards = signal<SummaryCard[]>([]);
  readonly apiChartData = signal<TrendPoint[]>([]);
  readonly apiRecentStocks = signal<MarketStock[]>([]);

  // Modal prediction state
  readonly selectedStock = signal<MarketStock | null>(null);
  readonly prediction = signal<PredictionResult | null>(null);
  readonly predicting = signal<boolean>(false);

  readonly marketIndices = [
    { name: 'NIFTY 50', value: '25,142.60', change: '+0.68%', up: true, exchange: 'NSE' },
    { name: 'SENSEX', value: '82,365.70', change: '+0.54%', up: true, exchange: 'BSE' },
    { name: 'BANK NIFTY', value: '51,890.30', change: '+0.82%', up: true, exchange: 'NSE' },
    { name: 'INDIA VIX', value: '13.45', change: '-2.18%', up: false, exchange: 'NSE' },
    { name: 'NIFTY IT', value: '36,920.15', change: '+1.14%', up: true, exchange: 'NSE' },
    { name: 'FINNIFTY', value: '23,895.40', change: '+0.74%', up: true, exchange: 'NSE' },
    { name: 'NIFTY MIDCAP', value: '59,120.80', change: '+0.92%', up: true, exchange: 'NSE' },
    { name: 'NIFTY AUTO', value: '26,480.35', change: '+1.05%', up: true, exchange: 'NSE' },
    { name: 'NIFTY PHARMA', value: '22,760.15', change: '-0.38%', up: false, exchange: 'NSE' },
    { name: 'NIFTY METAL', value: '9,410.60', change: '+1.42%', up: true, exchange: 'NSE' },
    { name: 'GOLD 10G', value: '₹74,850', change: '+0.22%', up: true, exchange: 'MCX' },
    { name: 'CRUDE OIL', value: '₹5,890', change: '-1.12%', up: false, exchange: 'MCX' },
    { name: 'RELIANCE', value: '₹1,274.00', change: '+0.88%', up: true, exchange: 'NSE' },
    { name: 'HDFCBANK', value: '₹1,642.50', change: '+0.45%', up: true, exchange: 'NSE' },
    { name: 'TCS', value: '₹4,120.00', change: '+1.30%', up: true, exchange: 'NSE' },
  ];

  readonly superAdminCards: SummaryCard[] = [
    { title: 'Users Managed', value: '2,847', change: '+12.5% this month', tone: 'positive' },
    { title: 'Stock Controls', value: '156', change: '8 policy updates today', tone: 'positive' },
    { title: 'Quality Checks', value: '42', change: '3 flagged for review', tone: 'neutral' },
    { title: 'Bills Managed', value: '89', change: '+7 reviewed this week', tone: 'positive' },
    { title: 'Stores Managed', value: '18', change: '2 require follow-up', tone: 'neutral' },
    { title: 'Customer Records', value: '384', change: '+11 updated today', tone: 'positive' },
  ];

  readonly superUserCards: SummaryCard[] = [
    { title: 'Stock Controls', value: '156', change: '8 policy updates today', tone: 'positive' },
    { title: 'Quality Checks', value: '42', change: '3 flagged for review', tone: 'neutral' },
    { title: 'Bills Managed', value: '89', change: '+7 reviewed this week', tone: 'positive' },
    { title: 'Stores Managed', value: '18', change: '2 branches need follow-up', tone: 'neutral' },
    { title: 'Customer Records', value: '384', change: '+11 updated today', tone: 'positive' },
  ];

  readonly agentCards: SummaryCard[] = [
    { title: 'Stocks Updated', value: '156', change: '+12 today', tone: 'positive' },
    { title: 'Products Added', value: '42', change: '+3 today', tone: 'positive' },
    { title: 'Bills Created', value: '89', change: '+7 this week', tone: 'positive' },
  ];

  readonly customerCards: SummaryCard[] = [
    { title: 'Orders Created', value: '12', change: '3 still in progress', tone: 'positive' },
    { title: 'Pending Payments', value: '₹13,260', change: '1 bill due today', tone: 'neutral' },
    { title: 'Products Matched', value: '28', change: '4 recommended this week', tone: 'positive' },
  ];

  readonly marketFeedLabel = computed(() =>
    this.user?.role === 'customer' ? 'Live context for customer actions' : 'Live context for operator decisions',
  );

  ngOnInit(): void {
    this.dashboardApi.getOverview().subscribe({
      next: (data) => {
        if (data?.summary_cards?.length) {
          this.apiCards.set(data.summary_cards);
        }
        if (data?.trend?.length) {
          this.apiChartData.set(data.trend);
        }
        if (data?.recent_stocks?.length) {
          this.apiRecentStocks.set(data.recent_stocks);
        }
      },
      error: () => {},
    });
  }

  get user() {
    return this.auth.user;
  }

  get summaryCards(): SummaryCard[] {
    const live = this.apiCards();
    if (live.length) {
      return live;
    }
    switch (this.user?.role as UserRole | undefined) {
      case 'super admin':
        return this.superAdminCards;
      case 'super user':
        return this.superUserCards;
      case 'agent':
        return this.agentCards;
      default:
        return this.customerCards;
    }
  }

  get chartData(): TrendPoint[] {
    return this.apiChartData().length ? this.apiChartData() : MARKET_TREND;
  }

  readonly showAllStocks = signal<boolean>(false);
  readonly initialStocksLimit = 5;

  get recentStocks(): MarketStock[] {
    return this.apiRecentStocks().length ? this.apiRecentStocks() : RECENT_STOCKS;
  }

  get visibleStocks(): MarketStock[] {
    return this.showAllStocks()
      ? this.recentStocks
      : this.recentStocks.slice(0, this.initialStocksLimit);
  }

  toggleStocksExpand(): void {
    this.showAllStocks.update((v) => !v);
  }

  get chartTitle(): string {
    return this.user?.role === 'customer' ? 'Customer Activity' : 'Use Case Activity Trend';
  }

  get chartSubtitle(): string {
    return this.user?.role === 'customer'
      ? 'Track recent orders, payments, and product searches.'
      : 'Monitor operational activity across mapped use cases.';
  }

  openPrediction(stock: MarketStock): void {
    this.selectedStock.set(stock);
    this.prediction.set(null);
    this.predicting.set(true);

    this.marketService.predictStock(stock.symbol).subscribe({
      next: (res) => {
        this.prediction.set(res);
        this.predicting.set(false);
      },
      error: () => {
        this.predicting.set(false);
      },
    });
  }

  closePrediction(): void {
    this.selectedStock.set(null);
    this.prediction.set(null);
  }
}
