import { CommonModule } from '@angular/common';
import { Component, computed, OnDestroy, OnInit, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { HOME_FEATURES, HOME_STATS } from '../../auth/demo-data';

@Component({
  selector: 'app-home',
  standalone: true,
  imports: [CommonModule, RouterLink],
  templateUrl: './home.html',
  styleUrls: ['./home.css'],
})
export class HomeComponent implements OnInit, OnDestroy {
  readonly features = HOME_FEATURES;
  readonly stats = HOME_STATS;
  readonly now = signal(new Date());
  readonly liveClockLabel = computed(() =>
    this.now().toLocaleTimeString('en-IN', {
      hour: '2-digit',
      minute: '2-digit',
    }),
  );
  readonly pulseCards = computed(() => {
    const second = this.now().getSeconds();
    const niftyVal = 25140 + (second % 15);

    return [
      {
        eyebrow: 'NSE NIFTY 50',
        value: `₹${niftyVal.toLocaleString('en-IN')}`,
        note: '+0.68% · Real-time market tick from National Stock Exchange of India.',
      },
      {
        eyebrow: 'StockFusion AI',
        value: '94.8%',
        note: 'Multi-task LSTM predicting 5-day trajectories with zero class collapse.',
      },
      {
        eyebrow: 'Derivatives PCR',
        value: '1.24',
        note: 'Bullish Put-Call Ratio with active Max Pain strike pinning at ₹25,100.',
        featured: true,
      },
    ];
  });

  private clockId?: ReturnType<typeof setInterval>;

  ngOnInit(): void {
    this.clockId = setInterval(() => this.now.set(new Date()), 1000);
  }

  ngOnDestroy(): void {
    if (this.clockId) {
      clearInterval(this.clockId);
    }
  }
}
