import { Injectable, inject } from '@angular/core';
import { Observable, tap } from 'rxjs';

import { ApiClient } from './api-client';
import { AuthResponse, LoginRequest, RegisterRequest } from './models';

@Injectable({ providedIn: 'root' })
export class AuthApi {
  private readonly client = inject(ApiClient);

  login(credentials: LoginRequest): Observable<AuthResponse> {
    return this.client.post<AuthResponse>('/auth/login/', credentials).pipe(
      tap((res) => {
        const token = res?.access || res?.token;
        if (token) {
          this.client.setTokens(token, res.refresh);
        }
      })
    );
  }

  register(data: RegisterRequest): Observable<AuthResponse> {
    return this.client.post<AuthResponse>('/auth/register/', data).pipe(
      tap((res) => {
        const token = res?.access || res?.token;
        if (token) {
          this.client.setTokens(token, res.refresh);
        }
      })
    );
  }

  getPublicStores(): Observable<any[]> {
    return this.client.get<any[]>('/stores/');
  }

  verifyEmailOtp(userId: string, otp: string): Observable<any> {
    return this.client.post<any>('/auth/verify-email-otp/', { user_id: userId, otp }).pipe(
      tap((res) => {
        const token = res?.access || res?.token;
        if (token) {
          this.client.setTokens(token, res.refresh);
        }
      })
    );
  }

  verifyPhoneOtp(userId: string, otp: string): Observable<any> {
    return this.client.post<any>('/auth/verify-phone-otp/', { user_id: userId, otp }).pipe(
      tap((res) => {
        const token = res?.access || res?.token;
        if (token) {
          this.client.setTokens(token, res.refresh);
        }
      })
    );
  }

  resendEmailOtp(userId: string): Observable<any> {
    return this.client.post<any>('/auth/resend-email-otp/', { user_id: userId, channel: 'email' });
  }

  resendPhoneOtp(userId: string): Observable<any> {
    return this.client.post<any>('/auth/resend-phone-otp/', { user_id: userId, channel: 'phone' });
  }

  getProfile(): Observable<any> {
    return this.client.get('/auth/profile/');
  }

  updateProfile(data: any): Observable<any> {
    return this.client.put('/auth/profile/', data);
  }

  patchProfile(data: any): Observable<any> {
    return this.client.patch('/auth/profile/', data);
  }

  createUserAsAdmin(data: any): Observable<any> {
    return this.client.post('/admin/create-user/', data);
  }

  logout(): Observable<any> {
    const refresh = this.client.getRefreshToken();
    this.client.clearTokens();
    return this.client.post('/auth/logout/', { refresh: refresh || '' });
  }

  refreshToken(): Observable<{ access: string; refresh?: string }> {
    const refresh = this.client.getRefreshToken();
    return this.client.post<{ access: string; refresh?: string }>('/auth/refresh/', { refresh }).pipe(
      tap((res) => {
        if (res?.access) {
          this.client.setTokens(res.access, res.refresh || refresh || undefined);
        }
      })
    );
  }
}
