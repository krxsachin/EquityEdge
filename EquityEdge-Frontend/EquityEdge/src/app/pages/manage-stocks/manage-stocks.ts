import { CommonModule } from '@angular/common';
import { Component, OnInit, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { AuthService } from '../../auth/auth-module';
import { MarketStock } from '../../auth/auth';
import { STOCK_MANAGEMENT } from '../../auth/demo-data';
import { MarketApi, OptionChainData, PredictionResult } from '../../core/api';

@Component({
  selector: 'app-manage-stocks',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './manage-stocks.html',
  styleUrls: ['./manage-stocks.css'],
})
export class ManageStocksComponent implements OnInit {
  readonly auth = inject(AuthService);
  private readonly marketApi = inject(MarketApi);

  stocks: MarketStock[] = [...STOCK_MANAGEMENT];

  // Modals & state
  readonly showAddStockModal = signal<boolean>(false);
  readonly showPredictionModal = signal<boolean>(false);
  readonly showOptionModal = signal<boolean>(false);
  readonly selectedStock = signal<MarketStock | null>(null);
  readonly predictionResult = signal<PredictionResult | null>(null);
  readonly optionChainData = signal<OptionChainData | null>(null);
  readonly loadingModal = signal<boolean>(false);
  readonly actionLoading = signal<boolean>(false);
  readonly notificationMsg = signal<string>('');
  readonly notificationType = signal<'success' | 'error'>('success');

  // Form model
  newStockSymbol = signal<string>('TATAMOTORS.NS');
  newStockName = signal<string>('Tata Motors Limited');
  newStockExchange = signal<string>('NSE');
  newStockPrice = signal<number>(980.50);
  newStockVolume = signal<string>('1.8M');

  ngOnInit(): void {
    this.loadStocks();
  }

  loadStocks(): void {
    this.marketApi.getStocks().subscribe({
      next: (data) => {
        if (data && data.length > 0) {
          this.stocks = data;
        }
      },
      error: () => {},
    });
  }

  readonly showAll = signal<boolean>(false);
  readonly initialLimit = 6;

  get visibleStocks(): MarketStock[] {
    return this.showAll() ? this.stocks : this.stocks.slice(0, this.initialLimit);
  }

  toggleExpand(): void {
    this.showAll.update((v) => !v);
  }

  get title(): string {
    return this.auth.user?.role === 'agent' ? 'Update Indian Stocks' : 'Manage Indian Stocks';
  }

  get subtitle(): string {
    return this.auth.user?.role === 'agent'
      ? 'Update tracked NSE & BSE stocks, pricing movement, and operational status.'
      : 'Manage tracked NSE & BSE equities, price movement, and trading volume across the platform.';
  }

  get buttonLabel(): string {
    return this.auth.user?.role === 'agent' ? 'Update Stock' : 'Add Indian Stock';
  }

  onHeaderButtonClick(): void {
    this.openAddStockModal();
  }

  openAddStockModal(): void {
    this.notificationMsg.set('');
    this.showAddStockModal.set(true);
  }

  closeAddStockModal(): void {
    this.showAddStockModal.set(false);
  }

  submitAddStock(): void {
    let sym = this.newStockSymbol().trim().toUpperCase();
    if (!sym) {
      this.showNotification('Symbol is required.', 'error');
      return;
    }

    if (this.newStockExchange() === 'BSE' && !sym.endsWith('.BO')) {
      sym += '.BO';
    } else if (this.newStockExchange() === 'NSE' && !sym.endsWith('.NS')) {
      sym += '.NS';
    }

    this.actionLoading.set(true);
    this.marketApi.createStock({
      symbol: sym,
      name: this.newStockName().trim(),
      exchange: this.newStockExchange(),
      current_price: Number(this.newStockPrice()) || 0,
      change_percent: 0.0,
      volume: 150000,
      status: 'Active',
    }).subscribe({
      next: (stock) => {
        this.actionLoading.set(false);
        this.closeAddStockModal();
        this.showNotification(`Stock ${stock.symbol} successfully registered in MongoDB!`, 'success');
        this.loadStocks();
      },
      error: (err) => {
        this.actionLoading.set(false);
        const msg = err?.error?.symbol?.[0] || err?.error?.detail || 'Failed to add Indian stock.';
        this.showNotification(msg, 'error');
      },
    });
  }

  toggleStockStatus(stock: MarketStock): void {
    const nextStatus = stock.status === 'Active' ? 'Halted' : 'Active';
    this.actionLoading.set(true);
    this.marketApi.updateStock(stock.symbol, { status: nextStatus }).subscribe({
      next: () => {
        this.actionLoading.set(false);
        stock.status = nextStatus;
        this.showNotification(`Trading status for ${stock.symbol} set to ${nextStatus}.`, 'success');
      },
      error: (err) => {
        this.actionLoading.set(false);
        const msg = err?.error?.detail || 'Failed to toggle status.';
        this.showNotification(msg, 'error');
      },
    });
  }

  openPrediction(stock: MarketStock): void {
    this.selectedStock.set(stock);
    this.predictionResult.set(null);
    this.loadingModal.set(true);
    this.showPredictionModal.set(true);

    this.marketApi.predictStock(stock.symbol, '6mo').subscribe({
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
  }

  openOptionChain(stock: MarketStock): void {
    this.selectedStock.set(stock);
    this.optionChainData.set(null);
    this.loadingModal.set(true);
    this.showOptionModal.set(true);

    this.marketApi.getOptionChain(stock.symbol).subscribe({
      next: (data) => {
        this.optionChainData.set(data);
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

  getExchange(stock: MarketStock): string {
    if (stock.exchange) return stock.exchange;
    return stock.symbol.endsWith('.BO') ? 'BSE' : 'NSE';
  }

  exchangeClass(stock: MarketStock): string {
    return this.getExchange(stock) === 'BSE' ? 'pill info' : 'pill success';
  }

  statusClass(status: string | undefined): string {
    return status === 'Active' ? 'pill success' : 'pill warning';
  }
}
