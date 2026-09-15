import { CommonModule } from '@angular/common';
import { Component, Input, signal } from '@angular/core';

import { DonutSegment } from '../../auth/auth';

@Component({
  selector: 'app-donut-chart',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './donut-chart.html',
  styleUrls: ['./donut-chart.css'],
})
export class DonutChartComponent {
  @Input() title = '';
  @Input() subtitle = '';
  @Input() centerLabel = '';
  @Input() centerValue = '';
  @Input() segments: DonutSegment[] = [];

  readonly hoveredIndex = signal<number | null>(null);

  setHover(index: number | null): void {
    this.hoveredIndex.set(index);
  }

  get gradient(): string {
    if (!this.segments?.length) {
      return 'conic-gradient(rgba(255, 255, 255, 0.1) 0% 100%)';
    }

    let cursor = 0;
    const stops = this.segments.map((segment) => {
      const start = cursor;
      cursor += segment.value;
      return `${segment.color} ${start}% ${cursor}%`;
    });

    return `conic-gradient(${stops.join(', ')})`;
  }
}

