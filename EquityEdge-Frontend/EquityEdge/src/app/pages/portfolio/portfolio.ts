import { CommonModule } from '@angular/common';
import { Component, OnInit, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { HOLDINGS } from '../../auth/demo-data';
import { DonutSegment, Holding, MarketApi, OptionChainData, PredictionResult } from '../../core/api';
import { DonutChartComponent } from '../../shared/donut-chart/donut-chart';
import { StockTrendChartComponent } from '../../shared/stock-chart/stock-chart';

@Component({
  selector: 'app-portfolio',
  standalone: true,
  imports: [CommonModule, FormsModule, DonutChartComponent, StockTrendChartComponent],
  templateUrl: './portfolio.html',
  styleUrls: ['./portfolio.css'],
})
export class PortfolioComponent implements OnInit {
  private readonly marketApi = inject(MarketApi);

  readonly apiHoldings = signal<Holding[]>([]);
  readonly showAddHoldingModal = signal<boolean>(false);
  readonly showPredictionModal = signal<boolean>(false);
  readonly showOptionModal = signal<boolean>(false);
  readonly selectedHolding = signal<Holding | null>(null);
  readonly predictionResult = signal<PredictionResult | null>(null);
  readonly optionChainData = signal<OptionChainData | null>(null);
  readonly loadingModal = signal<boolean>(false);
  readonly actionLoading = signal<boolean>(false);

  readonly newSymbol = signal<string>('RELIANCE');
  readonly newShares = signal<number>(10);
  readonly newAvgPrice = signal<number>(2950);
  readonly newExchange = signal<'NSE' | 'BSE'>('NSE');

  readonly notificationMsg = signal<string>('');
  readonly notificationType = signal<'success' | 'error'>('success');
  readonly searchQuery = signal<string>('');

  private readonly colors = ['#2dd4bf', '#0ea5e9', '#22c55e', '#f59e0b', '#ec4899', '#8b5cf6'];

  readonly displayCost = signal<number>(0);
  readonly displayValue = signal<number>(0);
  readonly displayPnl = signal<number>(0);
  readonly displayPnlPercent = signal<number>(0);

  ngOnInit(): void {
    this.loadPortfolio();
  }

  loadPortfolio(): void {
    this.actionLoading.set(true);
    this.marketApi.getPortfolioSummary().subscribe({
      next: (summary) => {
        this.actionLoading.set(false);
        if (summary?.holdings?.length) {
          this.apiHoldings.set(summary.holdings);
        }
        this.animateMetrics();
      },
      error: () => {
        this.actionLoading.set(false);
        this.animateMetrics();
      },
    });
  }

  animateMetrics(): void {
    const targetCost = this.totalCost;
    const targetValue = this.totalValue;
    const targetPnl = this.totalPnl;
    const targetPercent = this.pnlPercent;

    const duration = 750;
    const startTime = performance.now();
    const startCost = this.displayCost();
    const startValue = this.displayValue();
    const startPnl = this.displayPnl();
    const startPercent = this.displayPnlPercent();

    const step = (now: number) => {
      const elapsed = now - startTime;
      const progress = Math.min(elapsed / duration, 1);
      const ease = 1 - Math.pow(1 - progress, 3);

      this.displayCost.set(startCost + (targetCost - startCost) * ease);
      this.displayValue.set(startValue + (targetValue - startValue) * ease);
      this.displayPnl.set(startPnl + (targetPnl - startPnl) * ease);
      this.displayPnlPercent.set(startPercent + (targetPercent - startPercent) * ease);

      if (progress < 1) {
        requestAnimationFrame(step);
      } else {
        this.displayCost.set(targetCost);
        this.displayValue.set(targetValue);
        this.displayPnl.set(targetPnl);
        this.displayPnlPercent.set(targetPercent);
      }
    };

    requestAnimationFrame(step);
  }

  get holdings(): Holding[] {
    return this.apiHoldings().length ? this.apiHoldings() : HOLDINGS;
  }

  readonly showAllHoldings = signal<boolean>(false);
  readonly initialHoldingsLimit = 5;

  get filteredHoldings(): Holding[] {
    const q = this.searchQuery().trim().toLowerCase();
    if (!q) return this.holdings;
    return this.holdings.filter(
      (h) => h.symbol.toLowerCase().includes(q) || (h.name && h.name.toLowerCase().includes(q))
    );
  }

  get visibleHoldings(): Holding[] {
    return this.showAllHoldings()
      ? this.filteredHoldings
      : this.filteredHoldings.slice(0, this.initialHoldingsLimit);
  }

  toggleHoldingsExpand(): void {
    this.showAllHoldings.update((v) => !v);
  }

  get totalValue(): number {
    return this.holdings.reduce((sum, holding) => sum + holding.shares * holding.currentPrice, 0);
  }

  get totalCost(): number {
    return this.holdings.reduce((sum, holding) => sum + holding.shares * holding.avgPrice, 0);
  }

  get totalPnl(): number {
    return this.totalValue - this.totalCost;
  }

  get pnlPercent(): number {
    return this.totalCost > 0 ? (this.totalPnl / this.totalCost) * 100 : 0;
  }

  get segments(): DonutSegment[] {
    const total = this.totalValue;
    return this.holdings.map((holding, index) => {
      const val = holding.shares * holding.currentPrice;
      const pct = total > 0 ? Math.round((val / total) * 1000) / 10 : (holding.allocation || 0);
      return {
        label: holding.symbol,
        value: pct,
        color: this.colors[index % this.colors.length],
      };
    });
  }

  holdingPnl(avgPrice: number, currentPrice: number, shares: number): number {
    return (currentPrice - avgPrice) * shares;
  }

  holdingPnlPercent(avgPrice: number, currentPrice: number): number {
    return avgPrice > 0 ? ((currentPrice - avgPrice) / avgPrice) * 100 : 0;
  }

  openAddHoldingModal(): void {
    this.notificationMsg.set('');
    this.showAddHoldingModal.set(true);
  }

  closeAddHoldingModal(): void {
    this.showAddHoldingModal.set(false);
  }

  submitAddHolding(): void {
    const symbol = this.newSymbol().trim().toUpperCase();
    const shares = Number(this.newShares());
    const avgPrice = Number(this.newAvgPrice());

    if (!symbol || shares <= 0 || avgPrice <= 0) {
      this.showNotification('Please enter a valid stock symbol, share count, and purchase price.', 'error');
      return;
    }

    this.actionLoading.set(true);
    this.marketApi.addHolding({
      symbol,
      shares,
      avg_price: avgPrice,
      name: `${symbol} Equity`,
    }).subscribe({
      next: (res) => {
        this.actionLoading.set(false);
        this.closeAddHoldingModal();
        this.showNotification(`Successfully added ${shares} shares of ${symbol} to your portfolio!`, 'success');
        if (res?.holdings) {
          this.apiHoldings.set(res.holdings);
        } else {
          this.loadPortfolio();
        }
      },
      error: (err) => {
        this.actionLoading.set(false);
        const msg = err?.error?.detail || 'Failed to add holding.';
        this.showNotification(msg, 'error');
      },
    });
  }

  removeHolding(holding: Holding): void {
    if (!confirm(`Are you sure you want to remove ${holding.symbol} from your portfolio?`)) {
      return;
    }

    this.actionLoading.set(true);
    this.marketApi.removeHolding(holding.symbol).subscribe({
      next: (res) => {
        this.actionLoading.set(false);
        this.showNotification(`Removed ${holding.symbol} from your portfolio.`, 'success');
        if (res?.holdings) {
          this.apiHoldings.set(res.holdings);
        } else {
          this.loadPortfolio();
        }
      },
      error: (err) => {
        this.actionLoading.set(false);
        const msg = err?.error?.detail || 'Failed to remove holding.';
        this.showNotification(msg, 'error');
      },
    });
  }

  openPrediction(holding: Holding): void {
    this.selectedHolding.set(holding);
    this.predictionResult.set(null);
    this.loadingModal.set(true);
    this.showPredictionModal.set(true);

    this.marketApi.predictStock(holding.symbol).subscribe({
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
    this.selectedHolding.set(null);
    this.predictionResult.set(null);
  }

  openOptionChain(holding: Holding): void {
    this.selectedHolding.set(holding);
    this.optionChainData.set(null);
    this.loadingModal.set(true);
    this.showOptionModal.set(true);

    this.marketApi.getOptionChain(holding.symbol).subscribe({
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
    this.selectedHolding.set(null);
    this.optionChainData.set(null);
  }

  showNotification(msg: string, type: 'success' | 'error' = 'success'): void {
    this.notificationMsg.set(msg);
    this.notificationType.set(type);
    setTimeout(() => {
      if (this.notificationMsg() === msg) {
        this.notificationMsg.set('');
      }
    }, 5000);
  }
}
