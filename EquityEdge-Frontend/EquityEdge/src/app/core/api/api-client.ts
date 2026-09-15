import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpHeaders, HttpParams } from '@angular/common/http';
import { Observable, Subject, catchError, filter, map, switchMap, take, tap, throwError } from 'rxjs';

import { environment } from '../../../environments/environment';

@Injectable({ providedIn: 'root' })
export class ApiClient {
  private readonly http = inject(HttpClient);

  get baseUrl(): string {
    return localStorage.getItem('equityedge_api_url') || environment.apiUrl;
  }

  private readonly tokenKey = 'equityedge_access_token';
  private readonly refreshKey = 'equityedge_refresh_token';

  private isRefreshing = false;
  private readonly refreshSubject = new Subject<string | null>();

  getToken(): string | null {
    return localStorage.getItem(this.tokenKey);
  }

  setTokens(access: string, refresh?: string): void {
    localStorage.setItem(this.tokenKey, access);
    if (refresh) {
      localStorage.setItem(this.refreshKey, refresh);
    }
  }

  getRefreshToken(): string | null {
    return localStorage.getItem(this.refreshKey);
  }

  clearTokens(): void {
    localStorage.removeItem(this.tokenKey);
    localStorage.removeItem(this.refreshKey);
  }

  private isAuthEndpoint(endpoint: string): boolean {
    const clean = endpoint.toLowerCase();
    return clean.includes('/auth/login') || clean.includes('/auth/register') || clean.includes('/auth/token/refresh') || clean.includes('/auth/refresh');
  }

  private createHeaders(endpoint?: string, customHeaders?: Record<string, string>): HttpHeaders {
    let headers = new HttpHeaders({
      'Content-Type': 'application/json',
      ...customHeaders,
    });

    // Never attach Authorization header to authentication endpoints (avoids 401 from expired tokens during login/refresh)
    if (endpoint && this.isAuthEndpoint(endpoint)) {
      return headers;
    }

    const token = this.getToken();
    if (token) {
      headers = headers.set('Authorization', `Bearer ${token}`);
    }

    return headers;
  }

  private executeRefresh(): Observable<string> {
    if (this.isRefreshing) {
      return this.refreshSubject.pipe(
        filter((token): token is string => token !== null),
        take(1)
      );
    }

    this.isRefreshing = true;
    const refresh = this.getRefreshToken();
    const url = `${this.baseUrl}/auth/token/refresh/`;

    return this.http.post<{ access: string; refresh?: string }>(url, { refresh }).pipe(
      tap((res) => {
        this.isRefreshing = false;
        if (res?.access) {
          this.setTokens(res.access, res.refresh || refresh || undefined);
          this.refreshSubject.next(res.access);
        }
      }),
      map((res) => res.access),
      catchError((err) => {
        this.isRefreshing = false;
        this.refreshSubject.next(null);
        this.clearTokens();
        return throwError(() => err);
      })
    );
  }

  private requestWithRetry<T>(requestFn: () => Observable<T>, endpoint: string): Observable<T> {
    return requestFn().pipe(
      catchError((error) => {
        if (error?.status === 401 && !this.isAuthEndpoint(endpoint)) {
          const refresh = this.getRefreshToken();
          if (refresh) {
            return this.executeRefresh().pipe(
              switchMap(() => requestFn()),
              catchError((refreshErr) => {
                this.clearTokens();
                return throwError(() => error);
              })
            );
          } else {
            this.clearTokens();
          }
        }
        return throwError(() => error);
      })
    );
  }

  get<T>(endpoint: string, params?: Record<string, any>): Observable<T> {
    const url = `${this.baseUrl}${endpoint.startsWith('/') ? '' : '/'}${endpoint}`;
    let httpParams = new HttpParams();
    if (params) {
      Object.keys(params).forEach((key) => {
        if (params[key] !== undefined && params[key] !== null && params[key] !== '') {
          httpParams = httpParams.set(key, String(params[key]));
        }
      });
    }

    return this.requestWithRetry(
      () => this.http.get<T>(url, { headers: this.createHeaders(endpoint), params: httpParams }),
      endpoint
    );
  }

  post<T>(endpoint: string, body: any): Observable<T> {
    const url = `${this.baseUrl}${endpoint.startsWith('/') ? '' : '/'}${endpoint}`;
    return this.requestWithRetry(
      () => this.http.post<T>(url, body, { headers: this.createHeaders(endpoint) }),
      endpoint
    );
  }

  patch<T>(endpoint: string, body: any): Observable<T> {
    const url = `${this.baseUrl}${endpoint.startsWith('/') ? '' : '/'}${endpoint}`;
    return this.requestWithRetry(
      () => this.http.patch<T>(url, body, { headers: this.createHeaders(endpoint) }),
      endpoint
    );
  }

  put<T>(endpoint: string, body: any): Observable<T> {
    const url = `${this.baseUrl}${endpoint.startsWith('/') ? '' : '/'}${endpoint}`;
    return this.requestWithRetry(
      () => this.http.put<T>(url, body, { headers: this.createHeaders(endpoint) }),
      endpoint
    );
  }

  delete<T>(endpoint: string): Observable<T> {
    const url = `${this.baseUrl}${endpoint.startsWith('/') ? '' : '/'}${endpoint}`;
    return this.requestWithRetry(
      () => this.http.delete<T>(url, { headers: this.createHeaders(endpoint) }),
      endpoint
    );
  }

  downloadBlob(endpoint: string): Observable<Blob> {
    const url = `${this.baseUrl}${endpoint.startsWith('/') ? '' : '/'}${endpoint}`;
    return this.requestWithRetry(
      () => this.http.get(url, { headers: this.createHeaders(endpoint), responseType: 'blob' }),
      endpoint
    );
  }
}
