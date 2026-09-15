import { Injectable, inject } from '@angular/core';
import { Observable, catchError, map, of } from 'rxjs';

import { ApiClient } from './api-client';
import { UserAccountItem } from './models';

@Injectable({ providedIn: 'root' })
export class UsersApi {
  private readonly client = inject(ApiClient);

  getUsers(role?: string): Observable<UserAccountItem[]> {
    const endpoint = role
      ? `/admin/users/?role=${encodeURIComponent(role)}`
      : '/admin/users/';

    return this.client.get<any[]>(endpoint).pipe(
      catchError(() => {
        // Fallback to legacy auth users endpoint if admin endpoint fails
        const legacyEndpoint = role
          ? `/auth/users/by_role/?role=${encodeURIComponent(role)}`
          : '/auth/users/';
        return this.client.get<any[]>(legacyEndpoint);
      }),
      map((response) => {
        const list = Array.isArray(response) ? response : (response as any)?.results || [];
        return list.map((u: any) => {
          let normalizedStatus = 'Inactive';
          const rawStatus = (u.status || '').toLowerCase().trim();
          if (rawStatus === 'pending') {
            normalizedStatus = 'Pending';
          } else if (rawStatus === 'approved' || rawStatus === 'active' || u.is_active) {
            normalizedStatus = 'Active';
          } else if (rawStatus === 'rejected') {
            normalizedStatus = 'Rejected';
          } else if (rawStatus === 'suspended') {
            normalizedStatus = 'Suspended';
          }

          return {
            id: u.id,
            name: u.full_name || u.name || u.email,
            email: u.email,
            role: (u.role || 'customer').replace('_', ' '),
            status: normalizedStatus,
            phone: u.phone || '',
            created_at: u.created_at || u.date_joined || '',
            approved_by: u.approved_by || '',
            approved_at: u.approved_at || '',
            is_active: Boolean(u.is_active),
          };
        });
      })
    );
  }

  getPendingAgents(): Observable<UserAccountItem[]> {
    return this.client.get<any[]>('/admin/pending-agents/').pipe(
      map((response) => {
        const list = Array.isArray(response) ? response : (response as any)?.results || [];
        return list.map((u: any) => ({
          id: u.id,
          name: u.full_name || u.name || u.email,
          email: u.email,
          role: 'agent',
          status: 'Pending',
          phone: u.phone || '',
          created_at: u.created_at || u.date_joined || '',
          approved_by: u.approved_by || '',
          approved_at: u.approved_at || '',
          is_active: Boolean(u.is_active),
        }));
      })
    );
  }

  approveAgent(id: string | number): Observable<any> {
    return this.client.post<any>(`/admin/agents/${id}/approve/`, {});
  }

  rejectAgent(id: string | number): Observable<any> {
    return this.client.post<any>(`/admin/agents/${id}/reject/`, {});
  }

  createSuperUser(data: {
    name: string;
    email: string;
    password: string;
    phone?: string;
  }): Observable<any> {
    return this.client.post<any>('/admin/create-super-user/', {
      full_name: data.name,
      email: data.email,
      password: data.password,
      phone: data.phone || '',
    });
  }

  updateUserStatus(id: string | number, status: string): Observable<any> {
    return this.client.put<any>(`/admin/users/${id}/status/`, { status });
  }

  createUser(data: any): Observable<UserAccountItem> {
    return this.client.post<UserAccountItem>('/auth/users/', data);
  }

  updateUser(id: string | number, data: any): Observable<UserAccountItem> {
    return this.client.patch<UserAccountItem>(`/auth/users/${id}/`, data);
  }

  deleteUser(id: string | number): Observable<any> {
    return this.client.delete(`/auth/users/${id}/`);
  }
}

