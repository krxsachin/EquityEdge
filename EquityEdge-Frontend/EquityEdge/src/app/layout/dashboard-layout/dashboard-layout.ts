import { CommonModule, TitleCasePipe } from '@angular/common';
import { Component, OnDestroy, inject } from '@angular/core';
import { Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';

import { AuthService } from '../../auth/auth-module';
import { NAV_LINKS } from '../../auth/demo-data';
import { DashboardLink, UserRole } from '../../auth/auth';

@Component({
  selector: 'app-dashboard-layout',
  standalone: true,
  imports: [CommonModule, RouterOutlet, RouterLink, RouterLinkActive, TitleCasePipe],
  templateUrl: './dashboard-layout.html',
  styleUrls: ['./dashboard-layout.css'],
})
export class DashboardLayoutComponent implements OnDestroy {
  readonly auth = inject(AuthService);
  readonly exactMatchOptions = { exact: true };
  readonly looseMatchOptions = { exact: false };

  isMobileMenuOpen = false;

  constructor(private readonly router: Router) {}

  get user() {
    return this.auth.user;
  }

  get links(): DashboardLink[] {
    const role = (this.auth.user?.role ?? 'customer') as UserRole;
    return NAV_LINKS[role];
  }

  toggleMobileMenu(): void {
    this.isMobileMenuOpen = !this.isMobileMenuOpen;
    this.syncScrollLock();
  }

  closeMobileMenu(): void {
    if (this.isMobileMenuOpen) {
      this.isMobileMenuOpen = false;
      this.syncScrollLock();
    }
  }

  private syncScrollLock(): void {
    if (typeof document !== 'undefined') {
      if (this.isMobileMenuOpen) {
        document.body.classList.add('overflow-hidden');
        document.body.style.overflow = 'hidden';
      } else {
        document.body.classList.remove('overflow-hidden');
        document.body.style.overflow = '';
      }
    }
  }

  ngOnDestroy(): void {
    if (typeof document !== 'undefined') {
      document.body.classList.remove('overflow-hidden');
      document.body.style.overflow = '';
    }
  }

  logout(): void {
    this.closeMobileMenu();
    this.auth.logout();
    void this.router.navigate(['/login']);
  }

  getNavIcon(label: string): string {
    const l = label.toLowerCase();
    if (l.includes('dashboard')) return '📊';
    if (l.includes('search')) return '🔍';
    if (l.includes('recommendation')) return '⚡';
    if (l.includes('portfolio')) return '💼';
    if (l.includes('order')) return '📋';
    if (l.includes('payment') || l.includes('bill')) return '💳';
    if (l.includes('user') && !l.includes('customer')) return '👥';
    if (l.includes('customer')) return '🧑‍💼';
    if (l.includes('stock')) return '📈';
    if (l.includes('product')) return '🛡️';
    if (l.includes('store')) return '🏬';
    if (l.includes('profile')) return '👤';
    return '📌';
  }
}
