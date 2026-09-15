import { CommonModule } from '@angular/common';
import { Component, OnInit, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';

import { AuthService } from '../../auth/auth-module';
import { USER_ACCOUNTS } from '../../auth/demo-data';
import { UserAccountItem, UsersApi } from '../../core/api';

@Component({
  selector: 'app-manage-users',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './manage-users.html',
  styleUrls: ['./manage-users.css'],
})
export class ManageUsersComponent implements OnInit {
  readonly auth = inject(AuthService);
  readonly router = inject(Router);
  private readonly usersApi = inject(UsersApi);

  readonly apiUsers = signal<UserAccountItem[]>([]);
  readonly pendingAgents = signal<UserAccountItem[]>([]);
  readonly showAddUserModal = signal<boolean>(false);
  readonly showCreateSuperUserModal = signal<boolean>(false);
  readonly actionLoading = signal<boolean>(false);
  readonly notificationMsg = signal<string>('');
  readonly notificationType = signal<'success' | 'error'>('success');

  // Form fields for Add User modal
  newUserName = signal<string>('');
  newUserEmail = signal<string>('');
  newUserRole = signal<string>('customer');
  newUserPassword = signal<string>('Test@12345');
  newUserPhone = signal<string>('+91 98765 43210');

  // Form fields for Create Super User modal
  newSuperUserName = signal<string>('');
  newSuperUserEmail = signal<string>('');
  newSuperUserPhone = signal<string>('+91 98000 00099');
  newSuperUserPassword = signal<string>('SuperUser@123');

  ngOnInit(): void {
    this.loadUsers();
    this.loadPendingAgents();
  }

  get currentUserRole(): string {
    return (this.auth.user?.role || '').toLowerCase();
  }

  get isSuperAdmin(): boolean {
    return this.currentUserRole === 'super admin';
  }

  get isSuperUser(): boolean {
    return this.currentUserRole === 'super user';
  }

  get canManageAgents(): boolean {
    return this.isSuperAdmin || this.isSuperUser;
  }

  loadUsers(): void {
    this.usersApi.getUsers().subscribe({
      next: (data) => {
        if (data?.length) {
          this.apiUsers.set(data);
        }
      },
      error: () => {},
    });
  }

  loadPendingAgents(): void {
    if (!this.canManageAgents || this.isCustomerManagementView) return;
    this.usersApi.getPendingAgents().subscribe({
      next: (data) => {
        this.pendingAgents.set(data || []);
      },
      error: () => {
        this.pendingAgents.set([]);
      },
    });
  }

  approveAgent(agent: UserAccountItem): void {
    this.actionLoading.set(true);
    this.usersApi.approveAgent(agent.id).subscribe({
      next: () => {
        this.actionLoading.set(false);
        this.showNotification(`Operational Agent "${agent.name}" approved successfully!`, 'success');
        this.loadPendingAgents();
        this.loadUsers();
      },
      error: (err) => {
        this.actionLoading.set(false);
        const msg = err?.error?.detail || 'Failed to approve Operational Agent.';
        this.showNotification(msg, 'error');
      },
    });
  }

  rejectAgent(agent: UserAccountItem): void {
    this.actionLoading.set(true);
    this.usersApi.rejectAgent(agent.id).subscribe({
      next: () => {
        this.actionLoading.set(false);
        this.showNotification(`Operational Agent "${agent.name}" application rejected.`, 'success');
        this.loadPendingAgents();
        this.loadUsers();
      },
      error: (err) => {
        this.actionLoading.set(false);
        const msg = err?.error?.detail || 'Failed to reject Operational Agent.';
        this.showNotification(msg, 'error');
      },
    });
  }

  readonly showAll = signal<boolean>(false);
  readonly initialLimit = 5;

  get users(): UserAccountItem[] {
    return this.apiUsers().length ? this.apiUsers() : (USER_ACCOUNTS as unknown as UserAccountItem[]);
  }

  get visibleUsers(): UserAccountItem[] {
    return this.showAll() ? this.filteredUsers : this.filteredUsers.slice(0, this.initialLimit);
  }

  toggleExpand(): void {
    this.showAll.update((v) => !v);
  }

  get isCustomerManagementView(): boolean {
    return this.router.url.includes('/customers');
  }

  get title(): string {
    if (this.isCustomerManagementView) {
      return 'Manage Customer';
    }
    if (this.isSuperUser) {
      return 'Operational Agent Approvals & User Directory';
    }
    return 'Manage Users and Full Application';
  }

  get subtitle(): string {
    if (this.isCustomerManagementView) {
      return 'Review customer accounts connected to store and billing workflows.';
    }
    if (this.isSuperUser) {
      return 'Review and approve/reject pending Operational Agent requests and view accounts.';
    }
    return 'Super Admin exclusive control over users, roles, approvals, and whole-application access.';
  }

  get buttonLabel(): string {
    return this.isCustomerManagementView ? 'Add Customer' : 'Add User';
  }

  get filteredUsers() {
    return this.isCustomerManagementView
      ? this.users.filter((user) => user.role === 'customer')
      : this.users;
  }

  onHeaderButtonClick(): void {
    this.openAddUserModal();
  }

  openAddUserModal(): void {
    this.notificationMsg.set('');
    this.newUserName.set('');
    this.newUserEmail.set('');
    this.newUserRole.set(this.isCustomerManagementView ? 'customer' : 'agent');
    this.showAddUserModal.set(true);
  }

  closeAddUserModal(): void {
    this.showAddUserModal.set(false);
  }

  openCreateSuperUserModal(): void {
    this.notificationMsg.set('');
    this.newSuperUserName.set('');
    this.newSuperUserEmail.set('');
    this.newSuperUserPhone.set('+91 98000 00099');
    this.newSuperUserPassword.set('SuperUser@123');
    this.showCreateSuperUserModal.set(true);
  }

  closeCreateSuperUserModal(): void {
    this.showCreateSuperUserModal.set(false);
  }

  submitCreateSuperUser(): void {
    const name = this.newSuperUserName().trim();
    const email = this.newSuperUserEmail().trim().toLowerCase();
    const password = this.newSuperUserPassword().trim();
    const phone = this.newSuperUserPhone().trim();

    if (!name || !email || !password) {
      this.showNotification('Name, email, and password are required.', 'error');
      return;
    }

    this.actionLoading.set(true);
    this.usersApi.createSuperUser({ name, email, password, phone }).subscribe({
      next: (user) => {
        this.actionLoading.set(false);
        this.closeCreateSuperUserModal();
        this.showNotification(`Super User "${user.full_name || user.name || name}" provisioned successfully!`, 'success');
        this.loadUsers();
      },
      error: (err) => {
        this.actionLoading.set(false);
        const msg = err?.error?.email?.[0] || err?.error?.detail || 'Failed to provision Super User.';
        this.showNotification(msg, 'error');
      },
    });
  }

  submitAddUser(): void {
    const name = this.newUserName().trim();
    const email = this.newUserEmail().trim().toLowerCase();
    const password = this.newUserPassword().trim();

    if (!name || !email || !password) {
      this.showNotification('Name, email, and password are required.', 'error');
      return;
    }

    this.actionLoading.set(true);
    this.usersApi.createUser({
      name,
      email,
      password,
      role: this.newUserRole(),
      phone: this.newUserPhone().trim(),
    }).subscribe({
      next: (user) => {
        this.actionLoading.set(false);
        this.closeAddUserModal();
        this.showNotification(`User "${user.name}" (${user.role}) created successfully in MongoDB!`, 'success');
        this.loadUsers();
      },
      error: (err) => {
        this.actionLoading.set(false);
        const msg = err?.error?.email?.[0] || err?.error?.detail || 'Failed to create user.';
        this.showNotification(msg, 'error');
      },
    });
  }

  toggleUserStatus(user: UserAccountItem): void {
    const nextStatus = user.status === 'Active' ? 'Inactive' : 'Active';
    const apiStatus = nextStatus === 'Active' ? 'approved' : 'suspended';
    this.actionLoading.set(true);

    this.usersApi.updateUserStatus(user.id, apiStatus).subscribe({
      next: () => {
        this.actionLoading.set(false);
        user.status = nextStatus;
        this.showNotification(`Account status for ${user.name} changed to ${nextStatus}.`, 'success');
      },
      error: (err) => {
        // Fallback to legacy updateUser if admin endpoint fails
        this.usersApi.updateUser(user.id, { status: nextStatus }).subscribe({
          next: () => {
            this.actionLoading.set(false);
            user.status = nextStatus;
            this.showNotification(`Account status for ${user.name} changed to ${nextStatus}.`, 'success');
          },
          error: (fallbackErr) => {
            this.actionLoading.set(false);
            const msg = fallbackErr?.error?.detail || err?.error?.detail || 'Could not update user status.';
            this.showNotification(msg, 'error');
          },
        });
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

  roleClass(role: string): string {
    switch (role) {
      case 'super admin':
        return 'pill primary';
      case 'super user':
        return 'pill neutral';
      case 'agent':
        return 'pill warning';
      default:
        return 'pill success';
    }
  }

  statusClass(status: string): string {
    const s = (status || '').toLowerCase();
    if (s === 'active' || s === 'approved') return 'pill success';
    if (s === 'pending') return 'pill warning';
    if (s === 'rejected') return 'pill danger';
    return 'pill neutral';
  }
}

