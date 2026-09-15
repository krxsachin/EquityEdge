import { CommonModule } from '@angular/common';
import { Component, OnInit, inject, signal } from '@angular/core';
import { Router } from '@angular/router';

import { MarketStock } from '../../auth/auth';
import { MarketApi } from '../../core/api';
import { MarketService, OptionChainData, PredictionResult } from '../../shared/market.service';
import { StockTrendChartComponent } from '../../shared/stock-chart/stock-chart';

type RecommendationLabel = NonNullable<MarketStock['recommendation']>;

interface RecommendationGroup {
  label: RecommendationLabel;
  note: string;
  stocks: MarketStock[];
}

@Component({
  selector: 'app-recommendations',
  standalone: true,
  imports: [CommonModule, StockTrendChartComponent],
  templateUrl: './recommendations.html',
  styleUrls: ['./recommendations.css'],
})
export class RecommendationsComponent implements OnInit {
  private readonly marketService = inject(MarketService);
  private readonly marketApi = inject(MarketApi);
  private readonly router = inject(Router);

  recommendationGroups: RecommendationGroup[] = [];
  loading = true;

  readonly portfolioActionLoading = signal<boolean>(false);
  readonly portfolioNotification = signal<string>('');
  readonly portfolioNotificationType = signal<'success' | 'error'>('success');

  readonly showPredictionModal = signal<boolean>(false);
  readonly showOptionModal = signal<boolean>(false);
  readonly selectedStock = signal<MarketStock | null>(null);
  readonly predictionResult = signal<PredictionResult | null>(null);
  readonly optionChainData = signal<OptionChainData | null>(null);
  readonly loadingModal = signal<boolean>(false);
  readonly refreshing = signal<boolean>(false);

  readonly selectedFilter = signal<'ALL' | 'Buy' | 'Hold' | 'Sell'>('ALL');
  readonly searchQuery = signal<string>('');

  get filteredGroups(): RecommendationGroup[] {
    const filter = this.selectedFilter();
    const query = this.searchQuery().trim().toLowerCase();

    return this.recommendationGroups
      .filter((g) => filter === 'ALL' || g.label === filter)
      .map((g) => {
        if (!query) return g;
        return {
          ...g,
          stocks: g.stocks.filter(
            (s) =>
              s.symbol.toLowerCase().includes(query) ||
              (s.name && s.name.toLowerCase().includes(query)) ||
              (s.sector && s.sector.toLowerCase().includes(query))
          ),
        };
      });
  }

  getTotalCount(): number {
    return this.recommendationGroups.reduce((sum, g) => sum + g.stocks.length, 0);
  }

  getTotalFilteredCount(): number {
    return this.filteredGroups.reduce((sum, g) => sum + g.stocks.length, 0);
  }

  readonly initialCardsLimit = 5;
  readonly expandedGroups = signal<{ [key: string]: boolean }>({});

  isGroupExpanded(label: string): boolean {
    return !!this.expandedGroups()[label];
  }

  toggleGroupExpand(label: string): void {
    this.expandedGroups.update((map) => ({
      ...map,
      [label]: !map[label],
    }));
  }

  getVisibleStocksForGroup(group: RecommendationGroup): MarketStock[] {
    if (this.isGroupExpanded(group.label)) {
      return group.stocks;
    }
    return group.stocks.slice(0, this.initialCardsLimit);
  }

  getCount(label: RecommendationLabel): number {
    return this.recommendationGroups.find((g) => g.label === label)?.stocks.length || 0;
  }

  ngOnInit(): void {
    this.loadRecommendations();
  }

  loadRecommendations(): void {
    this.refreshing.set(true);
    this.marketService.getRecommendations().subscribe({
      next: (res) => {
        this.recommendationGroups = [
          {
            label: 'Buy',
            note: 'Strong upside signals with positive momentum detected by StockFusion AI model.',
            stocks: res.Buy,
          },
          {
            label: 'Hold',
            note: 'Balanced risk-adjusted positions recommended by the neural network.',
            stocks: res.Hold,
          },
          {
            label: 'Sell',
            note: 'Downside pressure or profit-locking alerts predicted by the model.',
            stocks: res.Sell,
          },
        ];
        this.loading = false;
        this.refreshing.set(false);
      },
      error: () => {
        this.loading = false;
        this.refreshing.set(false);
      },
    });
  }

  openPrediction(stock: MarketStock): void {
    this.selectedStock.set(stock);
    this.predictionResult.set(null);
    this.loadingModal.set(true);
    this.showPredictionModal.set(true);

    this.marketService.predictStock(stock.symbol).subscribe({
      next: (res) => {
        this.predictionResult.set(res);
        this.loadingModal.set(false);
      },
      error: () => {
        this.loadingModal.set(false);
      },
    });
  }

  closePredictionModal(): void {
    this.showPredictionModal.set(false);
    this.selectedStock.set(null);
    this.predictionResult.set(null);
  }

  openOptionChain(stock: MarketStock): void {
    this.selectedStock.set(stock);
    this.optionChainData.set(null);
    this.loadingModal.set(true);
    this.showOptionModal.set(true);

    this.marketService.getOptionChain(stock.symbol).subscribe({
      next: (res) => {
        this.optionChainData.set(res);
        this.loadingModal.set(false);
      },
      error: () => {
        this.loadingModal.set(false);
      },
    });
  }

  closeOptionModal(): void {
    this.showOptionModal.set(false);
    this.selectedStock.set(null);
    this.optionChainData.set(null);
  }

  recommendationPillClass(label: RecommendationLabel): string {
    switch (label) {
      case 'Buy':
        return 'pill success';
      case 'Sell':
        return 'pill danger';
      default:
        return 'pill warning';
    }
  }

  addToPortfolio(stock: MarketStock | null, shares: number = 10): void {
    if (!stock) return;
    this.portfolioActionLoading.set(true);
    const price = stock.price || (this.predictionResult()?.current_price ?? 1000);
    this.marketApi.addHolding({
      symbol: stock.symbol,
      name: stock.name || `${stock.symbol} Equity`,
      shares,
      avg_price: price,
    }).subscribe({
      next: () => {
        this.portfolioActionLoading.set(false);
        this.showPortfolioAlert(`Successfully added ${shares} shares of ${stock.symbol} to your portfolio!`, 'success');
      },
      error: (err) => {
        this.portfolioActionLoading.set(false);
        const msg = err?.error?.detail || 'Could not add stock to portfolio.';
        this.showPortfolioAlert(msg, 'error');
      },
    });
  }

  showPortfolioAlert(message: string, type: 'success' | 'error'): void {
    this.portfolioNotification.set(message);
    this.portfolioNotificationType.set(type);
    setTimeout(() => {
      this.portfolioNotification.set('');
    }, 4500);
  }

  goToPortfolio(): void {
    this.closePredictionModal();
    this.closeOptionModal();
    this.router.navigate(['/dashboard/portfolio']);
  }
}

