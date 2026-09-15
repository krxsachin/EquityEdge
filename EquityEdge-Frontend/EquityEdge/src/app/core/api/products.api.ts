import { Injectable, inject } from '@angular/core';
import { Observable, map } from 'rxjs';

import { ApiClient } from './api-client';
import { ProductItem } from './models';

@Injectable({ providedIn: 'root' })
export class ProductsApi {
  private readonly client = inject(ApiClient);

  getProducts(search?: string): Observable<ProductItem[]> {
    const params = search?.trim() ? { search: search.trim() } : undefined;
    return this.client.get<any[]>('/products/', params).pipe(
      map((response) => {
        const list = Array.isArray(response) ? response : (response as any)?.results || [];
        return list.map((item: any) => ({
          id: item.id,
          sku: item.sku,
          name: item.name,
          category: item.category,
          price: item.price || `₹${Number(item.unit_price || 0).toFixed(2)}`,
          unit_price: Number(item.unit_price) || 0,
          stock: Number(item.stock || item.stock_quantity) || 0,
          status: item.status || (Number(item.stock) > 250 ? 'In Stock' : 'Low Stock'),
          quality_status: item.quality_status || 'approved',
          description: item.description || '',
        }));
      })
    );
  }

  createProduct(data: { name: string; category: string; unit_price: number; description?: string }): Observable<ProductItem> {
    return this.client.post<ProductItem>('/products/', data);
  }

  updateQuality(id: string | number, quality_status: 'approved' | 'review' | 'flagged'): Observable<ProductItem> {
    return this.client.patch<ProductItem>(`/products/${id}/quality/`, { quality_status });
  }

  getCategories(): Observable<string[]> {
    return this.client.get<string[]>('/products/categories/');
  }
}
