import { Routes } from '@angular/router';

import { authGuard, guestGuard } from './auth/auth-guard';
import { DashboardLayoutComponent } from './layout/dashboard-layout/dashboard-layout';
import { BillsComponent } from './pages/bills/bills';
import { DashboardComponent } from './pages/dashboard/dashboard';
import { HomeComponent } from './pages/home/home';
import { LoginComponent } from './pages/login/login';
import { ManageProductsComponent } from './pages/manage-products/manage-products';
import { ManageStocksComponent } from './pages/manage-stocks/manage-stocks';
import { ManageUsersComponent } from './pages/manage-users/manage-users';
import { NotFoundComponent } from './pages/not-found/not-found';
import { OrdersComponent } from './pages/orders/orders';
import { PortfolioComponent } from './pages/portfolio/portfolio';
import { ProfileComponent } from './pages/profile/profile';
import { RecommendationsComponent } from './pages/recommendations/recommendations';
import { RegisterComponent } from './pages/register/register';
import { StockSearchComponent } from './pages/stocks-search/stocks-search';
import { StoresComponent } from './pages/stores/stores';

export const routes: Routes = [
  { path: '', component: HomeComponent },
  { path: 'login', component: LoginComponent, canActivate: [guestGuard] },
  { path: 'register', component: RegisterComponent, canActivate: [guestGuard] },
  {
    path: 'dashboard',
    component: DashboardLayoutComponent,
    canActivate: [authGuard],
    children: [
      { path: '', pathMatch: 'full', component: DashboardComponent },
      { path: 'search', component: StockSearchComponent, canActivate: [authGuard], data: { roles: ['customer'] } },
      { path: 'recommendations', component: RecommendationsComponent, canActivate: [authGuard], data: { roles: ['customer'] } },
      { path: 'portfolio', component: PortfolioComponent, canActivate: [authGuard], data: { roles: ['customer'] } },
      { path: 'users', component: ManageUsersComponent, canActivate: [authGuard], data: { roles: ['super admin', 'super user'] } },
      { path: 'customers', component: ManageUsersComponent, canActivate: [authGuard], data: { roles: ['super admin', 'super user'] } },
      { path: 'products', component: ManageProductsComponent, canActivate: [authGuard], data: { roles: ['super admin', 'super user', 'agent'] } },
      { path: 'stocks', component: ManageStocksComponent, canActivate: [authGuard], data: { roles: ['super admin', 'super user', 'agent'] } },
      { path: 'orders', component: OrdersComponent, canActivate: [authGuard], data: { roles: ['customer', 'super admin', 'super user'] } },
      { path: 'bills', component: BillsComponent, canActivate: [authGuard], data: { roles: ['super admin', 'super user', 'agent'] } },
      { path: 'payments', component: BillsComponent, canActivate: [authGuard], data: { roles: ['customer'] } },
      { path: 'stores', component: StoresComponent, canActivate: [authGuard], data: { roles: ['super admin', 'super user', 'agent'] } },
      { path: 'profile', component: ProfileComponent, canActivate: [authGuard], data: { roles: ['super admin', 'super user', 'agent', 'customer'] } },
    ],
  },
  { path: 'search', redirectTo: 'dashboard/search', pathMatch: 'full' },
  { path: 'recommendations', redirectTo: 'dashboard/recommendations', pathMatch: 'full' },
  { path: 'portfolio', redirectTo: 'dashboard/portfolio', pathMatch: 'full' },
  { path: 'users', redirectTo: 'dashboard/users', pathMatch: 'full' },
  { path: 'customers', redirectTo: 'dashboard/customers', pathMatch: 'full' },
  { path: 'products', redirectTo: 'dashboard/products', pathMatch: 'full' },
  { path: 'stocks', redirectTo: 'dashboard/stocks', pathMatch: 'full' },
  { path: 'orders', redirectTo: 'dashboard/orders', pathMatch: 'full' },
  { path: 'bills', redirectTo: 'dashboard/bills', pathMatch: 'full' },
  { path: 'payments', redirectTo: 'dashboard/payments', pathMatch: 'full' },
  { path: 'stores', redirectTo: 'dashboard/stores', pathMatch: 'full' },
  { path: 'profile', redirectTo: 'dashboard/profile', pathMatch: 'full' },
  { path: '**', component: NotFoundComponent },
];
