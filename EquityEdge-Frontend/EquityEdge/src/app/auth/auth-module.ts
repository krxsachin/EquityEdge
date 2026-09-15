import { Injectable, inject } from '@angular/core';
import { Observable, catchError, map, of, throwError } from 'rxjs';

import { DEMO_USERS } from './demo-data';
import { DemoUser, User, UserRole } from './auth';
import { AuthApi } from '../core/api';

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly authApi = inject(AuthApi);
  private readonly storageKey = 'equityedge-angular-user';
  private readonly accountsStorageKey = 'equityedge-angular-accounts';
  private readonly rememberedIdentifierKey = 'equityedge-remembered-identifier';
  private accounts = this.restoreAccounts();
  private currentUser = this.restoreUser();

  get user(): User | null {
    return this.currentUser;
  }

  get isAuthenticated(): boolean {
    return this.currentUser !== null;
  }

  getRememberedIdentifier(): string {
    return localStorage.getItem(this.rememberedIdentifierKey) || '';
  }

  setRememberedIdentifier(identifier: string, remember: boolean): void {
    if (remember && identifier?.trim()) {
      localStorage.setItem(this.rememberedIdentifierKey, identifier.trim());
    } else {
      localStorage.removeItem(this.rememberedIdentifierKey);
    }
  }

  login(identifier: string, password: string, rememberMe = false): Observable<User> {
    const trimmedId = identifier.trim();
    this.setRememberedIdentifier(trimmedId, rememberMe);

    return this.authApi
      .login({
        login_identifier: trimmedId,
        identifier: trimmedId,
        email: trimmedId,
        phone: trimmedId,
        password,
      })
      .pipe(
        map((res) => {
          const resUser = res?.user;
          const roleNormalized = (resUser?.role || 'customer').replace('_', ' ') as UserRole;
          const user: User = {
            id: resUser?.id,
            email: resUser?.email || (trimmedId.includes('@') ? trimmedId : ''),
            phone: resUser?.phone || (trimmedId.startsWith('+') || /^\d+$/.test(trimmedId) ? trimmedId : ''),
            name: resUser?.full_name || resUser?.name || trimmedId,
            role: roleNormalized,
          };
          this.setUser(user);
          return user;
        }),
        catchError((err) => {
          // Check offline demo accounts fallback
          const normId = trimmedId.toLowerCase();
          const cleanDigits = trimmedId.replace(/\D/g, '');
          const account = this.accounts.find((candidate) => {
            const candEmail = candidate.email.toLowerCase();
            const candPhone = (candidate.phone || '').replace(/\D/g, '');
            const isMatch =
              candEmail === normId ||
              (cleanDigits.length >= 8 && candPhone.endsWith(cleanDigits.slice(-10)));
            return isMatch && candidate.password === password;
          });

          if (account) {
            const user: User = {
              email: account.email,
              phone: account.phone,
              name: account.name,
              role: account.role,
            };
            this.setUser(user);
            return of(user);
          }

          let msg = 'Invalid credentials. Please verify your Email or Phone Number and Password.';
          if (err?.error) {
            if (typeof err.error === 'string') {
              msg = err.error;
            } else if (err.error.detail) {
              msg = err.error.detail;
            } else if (err.error.non_field_errors) {
              msg = Array.isArray(err.error.non_field_errors)
                ? err.error.non_field_errors.join(' ')
                : String(err.error.non_field_errors);
            }
          }
          return throwError(() => new Error(msg));
        })
      );
  }

  register(data: {
    name: string;
    email: string;
    phone?: string;
    password: string;
    confirmPassword?: string;
    role: UserRole;
    store_id: string;
    store_name?: string;
  }): Observable<any> {
    const roleNormalized = (data.role || '').toLowerCase().trim();
    if (
      roleNormalized === 'super admin' ||
      roleNormalized === 'super user' ||
      roleNormalized === 'super_admin' ||
      roleNormalized === 'super_user'
    ) {
      return throwError(
        () =>
          new Error(
            'Security violation: Super Admin and Super User accounts can only be provisioned by a verified System Administrator.'
          )
      );
    }

    return this.authApi
      .register({
        full_name: data.name,
        email: data.email,
        phone: data.phone,
        password: data.password,
        confirm_password: data.confirmPassword || data.password,
        role: data.role.replace(' ', '_'),
        store_id: data.store_id,
        store_name: data.store_name,
      })
      .pipe(
        map((res) => {
          return res;
        }),
        catchError((err) => {
          let msg = 'Registration failed. Please check your details.';
          if (err?.error) {
            if (typeof err.error === 'string') {
              msg = err.error;
            } else if (err.error.detail) {
              msg = err.error.detail;
            } else if (err.error.store_id) {
              msg = Array.isArray(err.error.store_id) ? err.error.store_id.join(' ') : String(err.error.store_id);
            } else if (err.error.email) {
              msg = Array.isArray(err.error.email) ? err.error.email.join(' ') : String(err.error.email);
            } else if (err.error.phone) {
              msg = Array.isArray(err.error.phone) ? err.error.phone.join(' ') : String(err.error.phone);
            } else if (err.error.non_field_errors) {
              msg = Array.isArray(err.error.non_field_errors)
                ? err.error.non_field_errors.join(' ')
                : String(err.error.non_field_errors);
            }
          }
          return throwError(() => new Error(msg));
        })
      );
  }

  verifyEmailOtp(userId: string, otp: string): Observable<any> {
    return this.authApi.verifyEmailOtp(userId, otp).pipe(
      map((res) => {
        if (res?.token && res?.user) {
          const resUser = res.user;
          const user: User = {
            id: resUser.id,
            email: resUser.email,
            phone: resUser.phone,
            name: resUser.full_name || resUser.name,
            role: (resUser.role || 'customer').replace('_', ' ') as UserRole,
            status: resUser.status,
            store_id: resUser.store_id,
            store_name: resUser.store_name,
            email_verified: res.email_verified,
            phone_verified: res.phone_verified,
          };
          this.setUser(user);
        }
        return res;
      }),
      catchError((err) => {
        const msg = err?.error?.detail || 'Email OTP verification failed.';
        return throwError(() => new Error(msg));
      })
    );
  }

  verifyPhoneOtp(userId: string, otp: string): Observable<any> {
    return this.authApi.verifyPhoneOtp(userId, otp).pipe(
      map((res) => {
        if (res?.token && res?.user) {
          const resUser = res.user;
          const user: User = {
            id: resUser.id,
            email: resUser.email,
            phone: resUser.phone,
            name: resUser.full_name || resUser.name,
            role: (resUser.role || 'customer').replace('_', ' ') as UserRole,
            status: resUser.status,
            store_id: resUser.store_id,
            store_name: resUser.store_name,
            email_verified: res.email_verified,
            phone_verified: res.phone_verified,
          };
          this.setUser(user);
        }
        return res;
      }),
      catchError((err) => {
        const msg = err?.error?.detail || 'Phone OTP verification failed.';
        return throwError(() => new Error(msg));
      })
    );
  }

  resendEmailOtp(userId: string): Observable<any> {
    return this.authApi.resendEmailOtp(userId).pipe(
      catchError((err) => {
        const msg = err?.error?.detail || 'Failed to resend email OTP.';
        return throwError(() => new Error(msg));
      })
    );
  }

  resendPhoneOtp(userId: string): Observable<any> {
    return this.authApi.resendPhoneOtp(userId).pipe(
      catchError((err) => {
        const msg = err?.error?.detail || 'Failed to resend phone OTP.';
        return throwError(() => new Error(msg));
      })
    );
  }

  updateProfile(name: string, email: string, password?: string, phone?: string): void {
    if (!this.currentUser) {
      return;
    }

    const previousEmail = this.currentUser.email;
    this.setUser({
      ...this.currentUser,
      name,
      email,
      phone: phone !== undefined ? phone : this.currentUser.phone,
    });

    this.accounts = this.accounts.map((account) =>
      account.email !== previousEmail
        ? account
        : {
            ...account,
            name,
            email,
            phone: phone !== undefined ? phone : account.phone,
            password: password?.trim() ? password : account.password,
          }
    );
    this.storeAccounts();

    this.authApi
      .updateProfile({
        full_name: name,
        email,
        phone: phone || undefined,
        password: password || undefined,
      })
      .subscribe({
        error: () => {},
      });
  }

  logout(): void {
    this.currentUser = null;
    localStorage.removeItem(this.storageKey);
    this.authApi.logout().subscribe({
      error: () => {},
    });
  }

  getRedirectUrlForRole(role?: UserRole | string): string {
    return '/dashboard';
  }

  private setUser(user: User): void {
    this.currentUser = user;
    localStorage.setItem(this.storageKey, JSON.stringify(user));
  }

  private storeAccounts(): void {
    localStorage.setItem(this.accountsStorageKey, JSON.stringify(this.accounts));
  }

  private restoreUser(): User | null {
    const rawValue = localStorage.getItem(this.storageKey);
    if (!rawValue) {
      return null;
    }

    try {
      const user = this.normalizeUser(JSON.parse(rawValue) as User);
      localStorage.setItem(this.storageKey, JSON.stringify(user));
      return user;
    } catch {
      localStorage.removeItem(this.storageKey);
      return null;
    }
  }

  private restoreAccounts(): DemoUser[] {
    const rawValue = localStorage.getItem(this.accountsStorageKey);
    if (!rawValue) {
      return DEMO_USERS.map((account) => this.normalizeAccount(account));
    }

    try {
      const accounts = (JSON.parse(rawValue) as DemoUser[]).map((account) =>
        this.normalizeAccount(account)
      );
      localStorage.setItem(this.accountsStorageKey, JSON.stringify(accounts));
      return accounts;
    } catch {
      localStorage.removeItem(this.accountsStorageKey);
      return DEMO_USERS.map((account) => this.normalizeAccount(account));
    }
  }

  private normalizeUser(user: User): User {
    return {
      ...user,
      email: this.normalizeEmail(user.email),
    };
  }

  private normalizeAccount(account: DemoUser): DemoUser {
    return {
      ...account,
      email: this.normalizeEmail(account.email),
    };
  }

  private normalizeEmail(email: string): string {
    switch (email) {
      case 'superadmin@stockwise.com':
        return 'superadmin@example.com';
      case 'superuser@stockwise.com':
        return 'superuser@example.com';
      case 'agent@stockwise.com':
        return 'agent@example.com';
      case 'customer@stockwise.com':
        return 'customer@example.com';
      default:
        return email;
    }
  }
}
