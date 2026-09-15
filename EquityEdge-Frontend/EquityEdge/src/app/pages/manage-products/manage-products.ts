import { CommonModule } from '@angular/common';
import { Component, OnInit, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { AuthService } from '../../auth/auth-module';
import { PRODUCTS } from '../../auth/demo-data';
import { ProductItem, ProductsApi } from '../../core/api';

@Component({
  selector: 'app-manage-products',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './manage-products.html',
  styleUrls: ['./manage-products.css'],
})
export class ManageProductsComponent implements OnInit {
  readonly auth = inject(AuthService);
  private readonly productsApi = inject(ProductsApi);

  readonly apiProducts = signal<ProductItem[]>([]);
  readonly showAddModal = signal<boolean>(false);
  readonly qualityReviewMode = signal<boolean>(false);
  readonly actionLoading = signal<boolean>(false);
  readonly notificationMsg = signal<string>('');
  readonly notificationType = signal<'success' | 'error'>('success');

  // Form model for new product
  newProductName = signal<string>('');
  newProductCategory = signal<string>('Equity ETF');
  newProductPrice = signal<number>(250);
  newProductStock = signal<number>(500);
  newProductDesc = signal<string>('');

  readonly categories: string[] = [
    'Equity ETF',
    'Index Fund',
    'Mutual Fund',
    'Sovereign Bond',
    'Commodity ETF',
    'Derivatives Hedge',
  ];

  ngOnInit(): void {
    this.loadProducts();
  }

  loadProducts(): void {
    this.productsApi.getProducts().subscribe({
      next: (items) => {
        if (items?.length) {
          this.apiProducts.set(items);
        }
      },
      error: () => {},
    });
  }

  readonly showAll = signal<boolean>(false);
  readonly initialLimit = 6;

  get products(): ProductItem[] {
    return this.apiProducts().length ? this.apiProducts() : (PRODUCTS as unknown as ProductItem[]);
  }

  get visibleProducts(): ProductItem[] {
    return this.showAll() ? this.products : this.products.slice(0, this.initialLimit);
  }

  toggleExpand(): void {
    this.showAll.update((v) => !v);
  }

  get title(): string {
    return this.auth.user?.role === 'super admin' || this.auth.user?.role === 'super user'
      ? 'Manage Product Quality'
      : 'Add Products';
  }

  get subtitle(): string {
    return this.auth.user?.role === 'super admin' || this.auth.user?.role === 'super user'
      ? 'Review product quality, status, and readiness across the application.'
      : 'Create and review products that agents can publish for customer workflows.';
  }

  get buttonLabel(): string {
    return this.auth.user?.role === 'super admin' ? 'Add Product' : 'Add Product';
  }

  onHeaderButtonClick(): void {
    this.openAddModal();
  }

  openAddModal(): void {
    this.notificationMsg.set('');
    this.newProductName.set('');
    this.newProductDesc.set('');
    this.showAddModal.set(true);
  }

  closeAddModal(): void {
    this.showAddModal.set(false);
  }

  submitAddProduct(): void {
    const name = this.newProductName().trim();
    if (!name) {
      this.showNotification('Product name is required.', 'error');
      return;
    }

    const price = Number(this.newProductPrice());
    if (price <= 0) {
      this.showNotification('Unit price must be greater than zero.', 'error');
      return;
    }

    this.actionLoading.set(true);
    this.productsApi.createProduct({
      name,
      category: this.newProductCategory(),
      unit_price: price,
      description: this.newProductDesc(),
    }).subscribe({
      next: (prod) => {
        this.actionLoading.set(false);
        this.closeAddModal();
        this.showNotification(`Product "${prod.name}" successfully created and saved to MongoDB!`, 'success');
        this.loadProducts();
      },
      error: (err) => {
        this.actionLoading.set(false);
        const msg = err?.error?.name?.[0] || err?.error?.detail || 'Failed to add product.';
        this.showNotification(msg, 'error');
      },
    });
  }

  updateQuality(product: ProductItem, qualityStatus: 'approved' | 'review' | 'flagged'): void {
    this.actionLoading.set(true);
    this.productsApi.updateQuality(product.id, qualityStatus).subscribe({
      next: () => {
        this.actionLoading.set(false);
        const statusTitle = qualityStatus.charAt(0).toUpperCase() + qualityStatus.slice(1);
        this.showNotification(`Quality status for "${product.name}" updated to "${statusTitle}".`, 'success');
        this.loadProducts();
      },
      error: (err) => {
        this.actionLoading.set(false);
        const msg = err?.error?.detail || 'Could not update quality status.';
        this.showNotification(msg, 'error');
      },
    });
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

  qualityClass(quality: string | undefined): string {
    switch (quality) {
      case 'approved':
        return 'pill success';
      case 'review':
        return 'pill warning';
      case 'flagged':
        return 'pill danger';
      default:
        return 'pill success';
    }
  }

  statusClass(status: string): string {
    switch (status) {
      case 'In Stock':
        return 'pill success';
      case 'Low Stock':
        return 'pill warning';
      default:
        return 'pill danger';
    }
  }
}
