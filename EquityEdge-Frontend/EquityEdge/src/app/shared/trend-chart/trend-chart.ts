import { CommonModule } from '@angular/common';
import {
  AfterViewInit,
  Component,
  ElementRef,
  Input,
  OnChanges,
  OnDestroy,
  SimpleChanges,
  ViewChild,
  signal,
} from '@angular/core';
import Chart from 'chart.js/auto';

import { TrendPoint } from '../../auth/auth';

@Component({
  selector: 'app-trend-chart',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './trend-chart.html',
  styleUrls: ['./trend-chart.css'],
})
export class TrendChartComponent implements AfterViewInit, OnChanges, OnDestroy {
  @ViewChild('trendCanvas', { static: false }) trendCanvas!: ElementRef<HTMLCanvasElement>;

  @Input() title = '';
  @Input() subtitle = '';
  @Input() data: TrendPoint[] = [];

  readonly selectedType = signal<'bar' | 'line'>('bar');
  private chart: Chart | null = null;

  ngAfterViewInit(): void {
    this.renderChart();
  }

  ngOnChanges(changes: SimpleChanges): void {
    if (changes['data'] && this.trendCanvas) {
      this.renderChart();
    }
  }

  ngOnDestroy(): void {
    this.destroyChart();
  }

  toggleType(type: 'bar' | 'line'): void {
    this.selectedType.set(type);
    this.renderChart();
  }

  private destroyChart(): void {
    if (this.chart) {
      this.chart.destroy();
      this.chart = null;
    }
  }

  private renderChart(): void {
    if (!this.trendCanvas?.nativeElement || !this.data?.length) return;
    this.destroyChart();

    const ctx = this.trendCanvas.nativeElement.getContext('2d');
    if (!ctx) return;

    const labels = this.data.map((p) => p.label);
    const values = this.data.map((p) => p.value);
    const type = this.selectedType();

    if (type === 'bar') {
      const barGradient = ctx.createLinearGradient(0, 0, 0, 240);
      barGradient.addColorStop(0, '#2dd4bf');
      barGradient.addColorStop(1, 'rgba(14, 165, 233, 0.35)');

      this.chart = new Chart(ctx, {
        type: 'bar',
        data: {
          labels,
          datasets: [
            {
              label: this.title || 'Market Trend',
              data: values,
              backgroundColor: barGradient,
              borderRadius: 6,
              hoverBackgroundColor: '#38bdf8',
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { display: false },
            tooltip: {
              backgroundColor: 'rgba(18, 18, 22, 0.95)',
              titleColor: '#e4e4e7',
              bodyColor: '#fafafa',
              borderColor: 'rgba(255, 255, 255, 0.12)',
              borderWidth: 1,
              padding: 10,
              callbacks: {
                label: (c) => ` ${c.dataset.label}: ${c.parsed.y?.toLocaleString('en-IN')}`,
              },
            },
          },
          scales: {
            x: {
              grid: { display: false },
              ticks: { color: '#a1a1aa', font: { size: 11 } },
            },
            y: {
              grid: { color: 'rgba(255, 255, 255, 0.05)' },
              ticks: {
                color: '#71717a',
                font: { size: 11 },
                callback: (v) => Number(v).toLocaleString('en-IN'),
              },
            },
          },
        },
      });
    } else {
      const lineGradient = ctx.createLinearGradient(0, 0, 0, 240);
      lineGradient.addColorStop(0, 'rgba(45, 212, 191, 0.35)');
      lineGradient.addColorStop(1, 'rgba(45, 212, 191, 0.0)');

      this.chart = new Chart(ctx, {
        type: 'line',
        data: {
          labels,
          datasets: [
            {
              label: this.title || 'Market Trend',
              data: values,
              borderColor: '#2dd4bf',
              backgroundColor: lineGradient,
              fill: true,
              tension: 0.35,
              borderWidth: 2.5,
              pointRadius: 4,
              pointBackgroundColor: '#2dd4bf',
              pointHoverRadius: 6,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { display: false },
            tooltip: {
              backgroundColor: 'rgba(18, 18, 22, 0.95)',
              titleColor: '#e4e4e7',
              bodyColor: '#fafafa',
              borderColor: 'rgba(255, 255, 255, 0.12)',
              borderWidth: 1,
              padding: 10,
              callbacks: {
                label: (c) => ` ${c.dataset.label}: ${c.parsed.y?.toLocaleString('en-IN')}`,
              },
            },
          },
          scales: {
            x: {
              grid: { color: 'rgba(255, 255, 255, 0.04)' },
              ticks: { color: '#a1a1aa', font: { size: 11 } },
            },
            y: {
              grid: { color: 'rgba(255, 255, 255, 0.05)' },
              ticks: {
                color: '#71717a',
                font: { size: 11 },
                callback: (v) => Number(v).toLocaleString('en-IN'),
              },
            },
          },
        },
      });
    }
  }
}
