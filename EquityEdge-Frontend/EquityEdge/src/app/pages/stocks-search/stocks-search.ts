import { CommonModule } from '@angular/common';
import { Component, OnInit, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';

import { MarketStock } from '../../auth/auth';
import { MarketApi } from '../../core/api';
import { MarketService, OptionChainData, PredictionResult } from '../../shared/market.service';
import { ScrollableTickerDirective } from '../../shared/scrollable-ticker.directive';
import { StockTrendChartComponent } from '../../shared/stock-chart/stock-chart';

@Component({
  selector: 'app-stock-search',
  standalone: true,
  imports: [CommonModule, FormsModule, StockTrendChartComponent, ScrollableTickerDirective],
  templateUrl: './stocks-search.html',
  styleUrls: ['./stocks-search.css'],
})
export class StockSearchComponent implements OnInit {
  private marketService = inject(MarketService);
  private marketApi = inject(MarketApi);
  private router = inject(Router);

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

  query = '';
  selectedExchange: 'ALL' | 'NSE' | 'BSE' = 'ALL';
  selectedSector: string = 'ALL';
  stocks: MarketStock[] = [];
  loading = true;

  // Portfolio action state
  portfolioActionLoading = false;
  portfolioNotification = '';
  portfolioNotificationType: 'success' | 'error' = 'success';

  // Prediction modal state
  selectedStock: MarketStock | null = null;
  predicting = false;
  prediction: PredictionResult | null = null;

  // Option Chain modal state
  selectedOptionStock: MarketStock | null = null;
  optionChain: OptionChainData | null = null;
  loadingOption = false;
  isOptionModalOpen = false;

  readonly popularSectors = ['ALL', 'Banking', 'Technology', 'Energy', 'Automobile', 'Pharma', 'Metals', 'FMCG'];

  resetFilters(): void {
    this.query = '';
    this.selectedExchange = 'ALL';
    this.selectedSector = 'ALL';
  }

  ngOnInit(): void {
    this.loadStocks();
  }

  loadStocks(): void {
    this.loading = true;
    this.marketService.getStocks().subscribe({
      next: (data) => {
        this.stocks = data;
        this.loading = false;
      },
      error: () => {
        this.loading = false;
      },
    });
  }

  get sectors(): string[] {
    const set = new Set<string>();
    this.stocks.forEach((s) => {
      if (s.sector) set.add(s.sector);
    });
    return ['ALL', ...Array.from(set).sort()];
  }

  get nseCount(): number {
    return this.stocks.filter((s) => (s.exchange === 'NSE' || s.symbol.endsWith('.NS'))).length;
  }

  get bseCount(): number {
    return this.stocks.filter((s) => (s.exchange === 'BSE' || s.symbol.endsWith('.BO'))).length;
  }

  get filteredStocks(): MarketStock[] {
    const term = this.query.trim().toLowerCase();

    return this.stocks.filter((stock) => {
      const matchesSearch =
        !term ||
        stock.symbol.toLowerCase().includes(term) ||
        stock.name.toLowerCase().includes(term) ||
        (stock.sector && stock.sector.toLowerCase().includes(term));

      const isBse = stock.exchange === 'BSE' || stock.symbol.endsWith('.BO');
      const matchesExchange =
        this.selectedExchange === 'ALL' ||
        (this.selectedExchange === 'NSE' && !isBse) ||
        (this.selectedExchange === 'BSE' && isBse);

      const matchesSector =
        this.selectedSector === 'ALL' ||
        stock.sector === this.selectedSector;

      return matchesSearch && matchesExchange && matchesSector;
    });
  }

  showAll = false;
  readonly initialLimit = 6;

  get visibleStocks(): MarketStock[] {
    return this.showAll ? this.filteredStocks : this.filteredStocks.slice(0, this.initialLimit);
  }

  toggleExpand(): void {
    this.showAll = !this.showAll;
  }

  getExchange(stock: MarketStock): 'NSE' | 'BSE' {
    if (stock.exchange) return stock.exchange;
    return stock.symbol.endsWith('.BO') ? 'BSE' : 'NSE';
  }

  exchangeBadgeClass(stock: MarketStock): string {
    return this.getExchange(stock) === 'BSE' ? 'exchange-badge exchange-badge--bse' : 'exchange-badge exchange-badge--nse';
  }

  recommendationClass(recommendation: string | undefined): string {
    switch (recommendation) {
      case 'Buy':
        return 'pill success';
      case 'Sell':
        return 'pill danger';
      default:
        return 'pill warning';
    }
  }

  pcrBadgeClass(sentiment: string | undefined): string {
    switch (sentiment) {
      case 'Bullish':
        return 'pill success';
      case 'Bearish':
        return 'pill danger';
      default:
        return 'pill warning';
    }
  }

  openPrediction(stock: MarketStock): void {
    this.selectedStock = stock;
    this.prediction = null;
    this.predicting = true;

    this.marketService.predictStock(stock.symbol).subscribe({
      next: (res) => {
        this.prediction = res;
        this.predicting = false;
      },
      error: (err) => {
        this.prediction = {
          success: false,
          symbol: stock.symbol,
          error: err?.message || 'Could not fetch prediction.',
        };
        this.predicting = false;
      },
    });
  }

  closeModal(): void {
    this.selectedStock = null;
    this.prediction = null;
  }

  openOptionChain(stock: MarketStock): void {
    this.selectedOptionStock = stock;
    this.optionChain = null;
    this.loadingOption = true;
    this.isOptionModalOpen = true;

    this.marketService.getOptionChain(stock.symbol).subscribe({
      next: (res) => {
        this.optionChain = res;
        this.loadingOption = false;
      },
      error: (err) => {
        this.optionChain = {
          success: false,
          symbol: stock.symbol,
          error: err?.message || 'Could not load option chain.',
        };
        this.loadingOption = false;
      },
    });
  }

  closeOptionModal(): void {
    this.isOptionModalOpen = false;
    this.selectedOptionStock = null;
    this.optionChain = null;
  }

  addToPortfolio(stock: MarketStock | null, shares: number = 10): void {
    if (!stock) return;
    this.portfolioActionLoading = true;
    const price = stock.price || (this.prediction?.current_price ?? 1000);
    this.marketApi.addHolding({
      symbol: stock.symbol,
      name: stock.name || `${stock.symbol} Equity`,
      shares,
      avg_price: price,
    }).subscribe({
      next: () => {
        this.portfolioActionLoading = false;
        this.showPortfolioAlert(`Successfully added ${shares} shares of ${stock.symbol} to your portfolio!`, 'success');
      },
      error: (err) => {
        this.portfolioActionLoading = false;
        const msg = err?.error?.detail || 'Could not add stock to portfolio.';
        this.showPortfolioAlert(msg, 'error');
      },
    });
  }

  showPortfolioAlert(message: string, type: 'success' | 'error'): void {
    this.portfolioNotification = message;
    this.portfolioNotificationType = type;
    setTimeout(() => {
      this.portfolioNotification = '';
    }, 4500);
  }

  goToPortfolio(): void {
    this.closeModal();
    this.closeOptionModal();
    this.router.navigate(['/dashboard/portfolio']);
  }
}
