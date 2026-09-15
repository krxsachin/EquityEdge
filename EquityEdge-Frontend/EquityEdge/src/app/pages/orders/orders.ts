import { CommonModule } from '@angular/common';
import { Component, OnInit, inject, signal, computed } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { AuthService } from '../../auth/auth-module';
import { ORDERS } from '../../auth/demo-data';
import { BillingApi, OrderItem, ProductItem, ProductsApi } from '../../core/api';

@Component({
  selector: 'app-orders',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './orders.html',
  styleUrls: ['./orders.css'],
})
export class OrdersComponent implements OnInit {
  private readonly auth = inject(AuthService);
  private readonly billingApi = inject(BillingApi);
  private readonly productsApi = inject(ProductsApi);

  readonly apiOrders = signal<OrderItem[]>([]);
  readonly showCreateModal = signal<boolean>(false);
  readonly availableProducts = signal<ProductItem[]>([]);
  readonly selectedProductId = signal<string>('');
  readonly selectedQuantity = signal<number>(1);
  readonly actionLoading = signal<boolean>(false);
  readonly notificationMsg = signal<string>('');
  readonly notificationType = signal<'success' | 'error'>('success');

  get isApprover(): boolean {
    const role = this.auth.user?.role;
    return role === 'super admin' || role === 'super user';
  }

  get isCustomer(): boolean {
    return this.auth.user?.role === 'customer';
  }

  get pageTitle(): string {
    return this.isApprover ? 'Approve & Manage Orders' : 'Create Orders';
  }

  get pageSubtitle(): string {
    return this.isApprover
      ? 'Review and authorize pending customer market orders or reject invalid requests.'
      : 'Create customer orders and track quantity, totals, and current status.';
  }

  readonly selectedProduct = computed(() => {
    const id = this.selectedProductId();
    return this.availableProducts().find((p) => String(p.id) === String(id));
  });

  readonly estimatedTotal = computed(() => {
    const prod = this.selectedProduct();
    const qty = this.selectedQuantity() || 1;
    const unitPrice = prod?.unit_price || 0;
    return unitPrice * qty;
  });

  ngOnInit(): void {
    this.loadOrders();
    this.loadProducts();
  }

  loadOrders(): void {
    this.billingApi.getOrders().subscribe({
      next: (data) => {
        if (data?.length) {
          this.apiOrders.set(data);
        }
      },
      error: () => {},
    });
  }

  loadProducts(): void {
    this.productsApi.getProducts().subscribe({
      next: (products) => {
        if (products?.length) {
          this.availableProducts.set(products);
          if (!this.selectedProductId()) {
            this.selectedProductId.set(String(products[0].id));
          }
        }
      },
      error: () => {},
    });
  }

  readonly showAll = signal<boolean>(false);
  readonly initialLimit = 5;

  get orders(): OrderItem[] {
    return this.apiOrders().length ? this.apiOrders() : (ORDERS as unknown as OrderItem[]);
  }

  get visibleOrders(): OrderItem[] {
    return this.showAll() ? this.orders : this.orders.slice(0, this.initialLimit);
  }

  toggleExpand(): void {
    this.showAll.update((v) => !v);
  }

  openCreateOrderModal(): void {
    this.notificationMsg.set('');
    if (!this.availableProducts().length) {
      this.loadProducts();
    }
    this.showCreateModal.set(true);
  }

  closeCreateModal(): void {
    this.showCreateModal.set(false);
  }

  onQuantityChange(val: number): void {
    this.selectedQuantity.set(Math.max(1, Math.min(1000, Number(val) || 1)));
  }

  onProductChange(productId: string): void {
    this.selectedProductId.set(productId);
  }

  submitCreateOrder(): void {
    const prodId = this.selectedProductId();
    const qty = this.selectedQuantity();
    if (!prodId) {
      this.showNotification('Please select a financial product.', 'error');
      return;
    }

    this.actionLoading.set(true);
    this.billingApi.createOrder({ product: prodId, quantity: qty }).subscribe({
      next: (res) => {
        this.actionLoading.set(false);
        this.showCreateModal.set(false);
        this.showNotification(`Order ${res?.order_number || 'created'} successfully recorded!`, 'success');
        this.loadOrders();
      },
      error: (err) => {
        this.actionLoading.set(false);
        const errMsg = err?.error?.detail || err?.error?.quantity?.[0] || 'Failed to place order.';
        this.showNotification(errMsg, 'error');
      },
    });
  }

  cancelOrder(order: OrderItem): void {
    const orderId = order.order_number || order.id;
    this.actionLoading.set(true);
    this.billingApi.updateOrderStatus(orderId, 'Cancelled').subscribe({
      next: () => {
        this.actionLoading.set(false);
        this.showNotification(`Order ${orderId} cancelled. Inventory restored.`, 'success');
        this.loadOrders();
      },
      error: (err) => {
        this.actionLoading.set(false);
        const msg = err?.error?.detail || 'Could not cancel order.';
        this.showNotification(msg, 'error');
      },
    });
  }

  approveOrder(order: OrderItem): void {
    const orderId = order.order_number || order.id;
    this.actionLoading.set(true);
    this.billingApi.updateOrderStatus(orderId, 'Completed').subscribe({
      next: () => {
        this.actionLoading.set(false);
        this.showNotification(`Order ${orderId} has been successfully approved!`, 'success');
        this.loadOrders();
      },
      error: (err) => {
        this.actionLoading.set(false);
        const msg = err?.error?.detail || 'Could not approve order.';
        this.showNotification(msg, 'error');
      },
    });
  }

  rejectOrder(order: OrderItem): void {
    const orderId = order.order_number || order.id;
    this.actionLoading.set(true);
    this.billingApi.updateOrderStatus(orderId, 'Cancelled').subscribe({
      next: () => {
        this.actionLoading.set(false);
        this.showNotification(`Order ${orderId} rejected. Inventory restored.`, 'success');
        this.loadOrders();
      },
      error: (err) => {
        this.actionLoading.set(false);
        const msg = err?.error?.detail || 'Could not reject order.';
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

  statusClass(status: string): string {
    switch (status) {
      case 'Completed':
        return 'pill success';
      case 'Pending':
        return 'pill warning';
      case 'Processing':
        return 'pill primary';
      default:
        return 'pill danger';
    }
  }
}
