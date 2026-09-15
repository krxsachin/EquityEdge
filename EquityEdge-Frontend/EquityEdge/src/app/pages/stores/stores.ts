import { CommonModule } from '@angular/common';
import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { AuthService } from '../../auth/auth-module';
import { STORES } from '../../auth/demo-data';
import { StoreApi, StoreItem } from '../../core/api';

@Component({
  selector: 'app-stores',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './stores.html',
  styleUrls: ['./stores.css'],
})
export class StoresComponent implements OnInit {
  private readonly storeApi = inject(StoreApi);
  readonly auth = inject(AuthService);

  readonly apiStores = signal<StoreItem[]>([]);
  readonly loading = signal<boolean>(false);
  readonly actionLoading = signal<boolean>(false);
  readonly notificationMsg = signal<string>('');
  readonly notificationType = signal<'success' | 'error'>('success');

  // Search, Filter, Sort & Pagination State
  readonly searchQuery = signal<string>('');
  readonly statusFilter = signal<string>('All');
  readonly sortBy = signal<string>('name_asc');
  readonly currentPage = signal<number>(1);
  readonly pageSize = signal<number>(6);

  // Add Store Modal State
  readonly showAddStoreModal = signal<boolean>(false);
  newStoreName = signal<string>('');
  newStoreId = signal<string>('');
  newStoreOwner = signal<string>('');
  newStoreEmail = signal<string>('');
  newStorePhone = signal<string>('');
  newStoreLocation = signal<string>('');
  newStoreStatus = signal<string>('Active');

  // Edit Store Modal State
  readonly showEditStoreModal = signal<boolean>(false);
  editStorePk = signal<string | number>('');
  editStoreName = signal<string>('');
  editStoreId = signal<string>('');
  editStoreOwner = signal<string>('');
  editStoreEmail = signal<string>('');
  editStorePhone = signal<string>('');
  editStoreLocation = signal<string>('');
  editStoreStatus = signal<string>('Active');

  // Delete Store Modal State
  readonly showDeleteModal = signal<boolean>(false);
  readonly storeToDelete = signal<StoreItem | null>(null);

  // Role Checks
  get currentUserRole(): string {
    return (this.auth.user?.role || '').toLowerCase();
  }

  get isSuperAdmin(): boolean {
    return this.currentUserRole === 'super admin';
  }

  get isSuperUser(): boolean {
    return this.currentUserRole === 'super user';
  }

  get canManageStores(): boolean {
    return this.isSuperAdmin || this.isSuperUser;
  }

  // Raw list fallback
  get allStores(): StoreItem[] {
    return this.apiStores().length ? this.apiStores() : (STORES as unknown as StoreItem[]);
  }

  // Summary Metrics
  readonly totalStoresCount = computed(() => this.allStores.length);
  readonly activeStoresCount = computed(() => this.allStores.filter((s) => s.status === 'Active').length);
  readonly maintenanceStoresCount = computed(() => this.allStores.filter((s) => s.status === 'Maintenance').length);
  readonly inactiveStoresCount = computed(() => this.allStores.filter((s) => s.status === 'Inactive').length);

  // Filtered & Sorted Stores
  readonly filteredStores = computed(() => {
    let result = [...this.allStores];

    // Status Filter
    const filter = this.statusFilter();
    if (filter !== 'All') {
      result = result.filter((s) => s.status.toLowerCase() === filter.toLowerCase());
    }

    // Search Query Filter (Store Name, Store ID, Location, Owner, Email, Phone)
    const query = this.searchQuery().toLowerCase().trim();
    if (query) {
      result = result.filter((s) => {
        const name = (s.name || '').toLowerCase();
        const code = (s.store_id || '').toLowerCase();
        const loc = (s.address || s.location || '').toLowerCase();
        const owner = (s.owner || s.manager || '').toLowerCase();
        const email = (s.email || '').toLowerCase();
        const phone = (s.phone || '').toLowerCase();
        return (
          name.includes(query) ||
          code.includes(query) ||
          loc.includes(query) ||
          owner.includes(query) ||
          email.includes(query) ||
          phone.includes(query)
        );
      });
    }

    // Sorting
    const sort = this.sortBy();
    result.sort((a, b) => {
      switch (sort) {
        case 'name_desc':
          return (b.name || '').localeCompare(a.name || '');
        case 'newest':
          return (b.created_at || '').localeCompare(a.created_at || '');
        case 'oldest':
          return (a.created_at || '').localeCompare(b.created_at || '');
        case 'id_asc':
          return (a.store_id || '').localeCompare(b.store_id || '');
        case 'name_asc':
        default:
          return (a.name || '').localeCompare(b.name || '');
      }
    });

    return result;
  });

  // Total Pages
  readonly totalPages = computed(() => {
    const count = this.filteredStores().length;
    return Math.max(1, Math.ceil(count / this.pageSize()));
  });

  // Paginated Stores
  readonly paginatedStores = computed(() => {
    const list = this.filteredStores();
    const page = Math.min(this.currentPage(), this.totalPages());
    const size = this.pageSize();
    const startIndex = (page - 1) * size;
    return list.slice(startIndex, startIndex + size);
  });

  ngOnInit(): void {
    this.loadStores();
  }

  loadStores(): void {
    this.loading.set(true);
    this.storeApi.getStores().subscribe({
      next: (data) => {
        this.loading.set(false);
        if (data?.length) {
          this.apiStores.set(data);
        }
      },
      error: () => {
        this.loading.set(false);
      },
    });
  }

  // Search & Filter controls
  onSearchChange(val: string): void {
    this.searchQuery.set(val);
    this.currentPage.set(1);
  }

  onStatusFilterChange(val: string): void {
    this.statusFilter.set(val);
    this.currentPage.set(1);
  }

  onSortChange(val: string): void {
    this.sortBy.set(val);
    this.currentPage.set(1);
  }

  resetFilters(): void {
    this.searchQuery.set('');
    this.statusFilter.set('All');
    this.sortBy.set('name_asc');
    this.currentPage.set(1);
  }

  // Pagination navigation
  goToPage(page: number): void {
    if (page >= 1 && page <= this.totalPages()) {
      this.currentPage.set(page);
    }
  }

  nextPage(): void {
    if (this.currentPage() < this.totalPages()) {
      this.currentPage.update((p) => p + 1);
    }
  }

  prevPage(): void {
    if (this.currentPage() > 1) {
      this.currentPage.update((p) => p - 1);
    }
  }

  // Add Store
  openAddStoreModal(): void {
    if (!this.canManageStores) {
      this.showNotification('You do not have permission to add new stores.', 'error');
      return;
    }
    this.newStoreName.set('');
    this.newStoreId.set('');
    this.newStoreOwner.set('');
    this.newStoreEmail.set('');
    this.newStorePhone.set('');
    this.newStoreLocation.set('');
    this.newStoreStatus.set('Active');
    this.showAddStoreModal.set(true);
  }

  closeAddStoreModal(): void {
    this.showAddStoreModal.set(false);
  }

  submitAddStore(): void {
    if (!this.canManageStores) {
      this.showNotification('Unauthorized action.', 'error');
      return;
    }

    const name = this.newStoreName().trim();
    const address = this.newStoreLocation().trim();
    const store_id = this.newStoreId().trim();
    const owner = this.newStoreOwner().trim();
    const email = this.newStoreEmail().trim();
    const phone = this.newStorePhone().trim();

    if (!name) {
      this.showNotification('Store name is required.', 'error');
      return;
    }
    if (!address) {
      this.showNotification('Store address / location is required.', 'error');
      return;
    }
    if (email && !this.isValidEmail(email)) {
      this.showNotification('Please enter a valid email address.', 'error');
      return;
    }

    this.actionLoading.set(true);
    this.storeApi
      .createStore({
        name,
        store_id: store_id || undefined,
        owner: owner || undefined,
        email: email || undefined,
        phone: phone || undefined,
        location: address,
        address: address,
        status: this.newStoreStatus(),
      })
      .subscribe({
        next: (store) => {
          this.actionLoading.set(false);
          this.closeAddStoreModal();
          this.showNotification(`Store "${store.name}" (${store.store_id}) successfully created!`, 'success');
          this.loadStores();
        },
        error: (err) => {
          this.actionLoading.set(false);
          const msg =
            err?.error?.name?.[0] ||
            err?.error?.store_id?.[0] ||
            err?.error?.email?.[0] ||
            err?.error?.detail ||
            'Failed to create store.';
          this.showNotification(msg, 'error');
        },
      });
  }

  // Edit Store
  openEditStoreModal(store: StoreItem): void {
    if (!this.canManageStores) {
      this.showNotification('You do not have permission to edit stores.', 'error');
      return;
    }
    this.editStorePk.set(store.id);
    this.editStoreName.set(store.name);
    this.editStoreId.set(store.store_id || '');
    this.editStoreOwner.set(store.owner || store.manager || '');
    this.editStoreEmail.set(store.email || '');
    this.editStorePhone.set(store.phone || '');
    this.editStoreLocation.set(store.address || store.location || '');
    this.editStoreStatus.set(store.status);
    this.showEditStoreModal.set(true);
  }

  closeEditStoreModal(): void {
    this.showEditStoreModal.set(false);
  }

  submitEditStore(): void {
    if (!this.canManageStores) {
      this.showNotification('Unauthorized action.', 'error');
      return;
    }

    const id = this.editStorePk();
    const name = this.editStoreName().trim();
    const address = this.editStoreLocation().trim();
    const store_id = this.editStoreId().trim();
    const owner = this.editStoreOwner().trim();
    const email = this.editStoreEmail().trim();
    const phone = this.editStorePhone().trim();

    if (!name) {
      this.showNotification('Store name is required.', 'error');
      return;
    }
    if (!address) {
      this.showNotification('Store address / location is required.', 'error');
      return;
    }
    if (email && !this.isValidEmail(email)) {
      this.showNotification('Please enter a valid email address.', 'error');
      return;
    }

    this.actionLoading.set(true);
    this.storeApi
      .updateStore(id, {
        name,
        store_id: store_id || undefined,
        owner: owner || undefined,
        email: email || undefined,
        phone: phone || undefined,
        location: address,
        address: address,
        status: this.editStoreStatus(),
      })
      .subscribe({
        next: (updated) => {
          this.actionLoading.set(false);
          this.closeEditStoreModal();
          this.showNotification(`Store "${updated.name}" updated successfully!`, 'success');
          this.loadStores();
        },
        error: (err) => {
          this.actionLoading.set(false);
          const msg =
            err?.error?.name?.[0] ||
            err?.error?.store_id?.[0] ||
            err?.error?.email?.[0] ||
            err?.error?.detail ||
            'Failed to update store.';
          this.showNotification(msg, 'error');
        },
      });
  }

  // Delete Store with Confirmation
  openDeleteModal(store: StoreItem): void {
    if (!this.canManageStores) {
      this.showNotification('You do not have permission to delete stores.', 'error');
      return;
    }
    this.storeToDelete.set(store);
    this.showDeleteModal.set(true);
  }

  closeDeleteModal(): void {
    this.showDeleteModal.set(false);
    this.storeToDelete.set(null);
  }

  confirmDeleteStore(): void {
    const store = this.storeToDelete();
    if (!store || !this.canManageStores) return;

    this.actionLoading.set(true);
    this.storeApi.deleteStore(store.id).subscribe({
      next: () => {
        this.actionLoading.set(false);
        this.closeDeleteModal();
        this.showNotification(`Store "${store.name}" was permanently removed from MongoDB.`, 'success');
        this.loadStores();
      },
      error: (err) => {
        this.actionLoading.set(false);
        const msg = err?.error?.detail || 'Failed to delete store.';
        this.showNotification(msg, 'error');
      },
    });
  }

  // Quick Status Toggle
  toggleStoreStatus(store: StoreItem): void {
    if (!this.canManageStores) {
      this.showNotification('You do not have permission to modify store status.', 'error');
      return;
    }

    const nextStatus = store.status === 'Active' ? 'Maintenance' : 'Active';
    this.actionLoading.set(true);
    this.storeApi.updateStore(store.id, { status: nextStatus }).subscribe({
      next: (updated) => {
        this.actionLoading.set(false);
        store.status = updated.status;
        this.showNotification(`Store "${store.name}" status set to ${updated.status}.`, 'success');
      },
      error: (err) => {
        this.actionLoading.set(false);
        const msg = err?.error?.detail || 'Could not update store status.';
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
    const s = (status || '').toLowerCase();
    if (s === 'active') return 'pill success';
    if (s === 'maintenance') return 'pill warning';
    return 'pill inactive';
  }

  formatDate(dateStr?: string): string {
    if (!dateStr) return 'N/A';
    try {
      const d = new Date(dateStr);
      return isNaN(d.getTime()) ? 'N/A' : d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
    } catch {
      return 'N/A';
    }
  }

  private isValidEmail(email: string): boolean {
    return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
  }
}
