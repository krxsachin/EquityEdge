export type UserRole = 'super admin' | 'super user' | 'agent' | 'customer';

export interface User {
  id?: string;
  name: string;
  email: string;
  phone?: string;
  role: UserRole;
  status?: string;
  email_verified?: boolean;
  phone_verified?: boolean;
  store_id?: string;
  store_name?: string;
}

export interface DemoUser extends User {
  password: string;
}

export interface DashboardLink {
  path: string;
  label: string;
  exact?: boolean;
}

export interface TrendPoint {
  label: string;
  value: number;
}

export interface MarketStock {
  symbol: string;
  name: string;
  price: number;
  change: number;
  sector?: string;
  exchange?: 'NSE' | 'BSE';
  recommendation?: 'Buy' | 'Hold' | 'Sell';
  volume?: string;
  status?: string;
}

export interface Holding {
  symbol: string;
  name: string;
  shares: number;
  avgPrice: number;
  currentPrice: number;
  allocation: number;
  exchange?: 'NSE' | 'BSE';
}

export interface DonutSegment {
  label: string;
  value: number;
  color: string;
}
