import { Injectable, inject } from '@angular/core';
import { Observable, map } from 'rxjs';

import { ApiClient } from './api-client';
import { StoreItem } from './models';

@Injectable({ providedIn: 'root' })
export class StoreApi {
  private readonly client = inject(ApiClient);

  getStores(params?: { search?: string; status?: string; ordering?: string }): Observable<StoreItem[]> {
    const queryParams: Record<string, string> = {};
    if (params?.search?.trim()) {
      queryParams['search'] = params.search.trim();
    }
    if (params?.status && params.status !== 'All') {
      queryParams['status'] = params.status;
    }
    if (params?.ordering) {
      queryParams['ordering'] = params.ordering;
    }

    const query = Object.keys(queryParams).length > 0 ? queryParams : undefined;

    return this.client.get<any[]>('/store/stores/', query).pipe(
      map((response) => {
        const list = Array.isArray(response) ? response : (response as any)?.results || [];
        return list.map((item: any) => this.mapStore(item));
      })
    );
  }

  getCustomerProfiles(storeId?: string): Observable<any[]> {
    const endpoint = storeId ? `/store/customers/by-store/${storeId}/` : '/store/customers/';
    return this.client.get<any[]>(endpoint);
  }

  createStore(data: Partial<StoreItem>): Observable<StoreItem> {
    return this.client.post<any>('/store/stores/', data).pipe(
      map((item: any) => this.mapStore(item))
    );
  }

  updateStore(id: string | number, data: Partial<StoreItem>): Observable<StoreItem> {
    return this.client.patch<any>(`/store/stores/${id}/`, data).pipe(
      map((item: any) => this.mapStore(item))
    );
  }

  deleteStore(id: string | number): Observable<any> {
    return this.client.delete(`/store/stores/${id}/`);
  }

  private mapStore(item: any): StoreItem {
    let normalizedStatus = 'Active';
    const s = strLower(item.status);
    if (s === 'maintenance') {
      normalizedStatus = 'Maintenance';
    } else if (s === 'inactive') {
      normalizedStatus = 'Inactive';
    }

    return {
      id: item.id,
      store_id: item.store_id || `STR-${String(item.id).slice(-3).toUpperCase()}`,
      name: item.name,
      location: item.location,
      address: item.address || item.location,
      manager: item.manager || item.manager_name || item.owner || 'Branch Manager',
      manager_id: item.manager_id,
      manager_name: item.manager_name,
      owner: item.owner || item.manager || 'Branch Manager',
      email: item.email || '',
      phone: item.phone || '',
      status: normalizedStatus,
      created_at: item.created_at,
      updated_at: item.updated_at,
    };
  }
}

function strLower(val: any): string {
  return typeof val === 'string' ? val.toLowerCase().trim() : '';
}

