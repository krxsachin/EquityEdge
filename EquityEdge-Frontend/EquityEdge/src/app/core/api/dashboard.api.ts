import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { ApiClient } from './api-client';
import { DashboardOverviewResponse } from './models';

@Injectable({ providedIn: 'root' })
export class DashboardApi {
  private readonly client = inject(ApiClient);

  getOverview(): Observable<DashboardOverviewResponse> {
    return this.client.get<DashboardOverviewResponse>('/dashboard/overview/');
  }
}
