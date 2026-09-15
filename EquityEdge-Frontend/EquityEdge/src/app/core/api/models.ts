export type UserRole = 'super admin' | 'super user' | 'agent' | 'customer';

export interface User {
  id?: string;
  name: string;
  email: string;
  role: UserRole;
  phone?: string;
  status?: string;
  email_verified?: boolean;
  phone_verified?: boolean;
  store_id?: string;
  store_name?: string;
}

export interface DemoUser extends User {
  password: string;
}

export interface AuthResponse {
  token?: string;
  access?: string;
  refresh?: string;
  status?: string;
  detail?: string;
  requires_verification?: 'email' | 'phone';
  user_id?: string;
  email?: string;
  phone?: string;
  store_id?: string;
  store_name?: string;
  email_verified?: boolean;
  phone_verified?: boolean;
  email_otp?: {
    expires_in_seconds?: number;
    resend_cooldown_seconds?: number;
    resend_available_at?: string;
    debug_code?: string;
  };
  phone_otp?: {
    expires_in_seconds?: number;
    resend_cooldown_seconds?: number;
    resend_available_at?: string;
    debug_code?: string;
  };
  user: {
    id: string;
    email: string;
    name: string;
    full_name?: string;
    role: string;
    status?: string;
    phone?: string;
    email_verified?: boolean;
    phone_verified?: boolean;
    store_id?: string;
    store_name?: string;
  };
}

export interface LoginRequest {
  login_identifier?: string;
  identifier?: string;
  email?: string;
  phone?: string;
  password: string;
}

export interface RegisterRequest {
  full_name: string;
  email: string;
  phone?: string;
  password: string;
  confirm_password?: string;
  role?: string;
  store_id: string;
  store_name?: string;
}

export interface VerifyOtpRequest {
  user_id: string;
  otp: string;
}

export interface ResendOtpRequest {
  user_id: string;
  channel?: 'email' | 'phone';
}

export interface OtpResponse {
  detail: string;
  channel?: string;
  email_verified?: boolean;
  phone_verified?: boolean;
  is_active?: boolean;
  status?: string;
  role?: string;
  token?: string;
  access?: string;
  refresh?: string;
  expires_in_seconds?: number;
  resend_cooldown_seconds?: number;
  resend_available_at?: string;
  debug_code?: string;
  user?: any;
}

export interface SummaryCard {
  title: string;
  value: string;
  change: string;
  tone: 'positive' | 'negative' | 'neutral';
}

export interface TrendPoint {
  label: string;
  value: number;
}

export interface DashboardOverviewResponse {
  user?: any;
  summary_cards: SummaryCard[];
  trend: TrendPoint[];
  recent_stocks: MarketStock[];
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

export interface GroupedRecommendations {
  Buy: MarketStock[];
  Hold: MarketStock[];
  Sell: MarketStock[];
}

export interface OptionStrike {
  strike: number;
  is_atm: boolean;
  call_oi: number;
  call_change_oi: number;
  call_ltp: number;
  call_iv: number;
  put_ltp: number;
  put_iv: number;
  put_oi: number;
  put_change_oi: number;
}

export interface OptionChainData {
  success: boolean;
  symbol: string;
  spot_price?: number;
  expiry_date?: string;
  atm_strike?: number;
  atm_iv?: number;
  pcr?: number;
  pcr_sentiment?: 'Bullish' | 'Bearish' | 'Neutral';
  max_pain?: number;
  total_call_oi?: number;
  total_put_oi?: number;
  strikes?: OptionStrike[];
  error?: string;
}

export interface FuturePredictionDay {
  day: number;
  date: string;
  predicted_price: number;
  expected_return_pct: number;
  lower_bound?: number;
  upper_bound?: number;
}

export interface PredictionResult {
  success: boolean;
  symbol: string;
  as_of_date?: string;
  current_price?: number;
  predicted_price?: number;
  tomorrow_price?: number;
  target_price?: number;
  trend?: 'UP' | 'DOWN';
  signal?: 'BUY' | 'HOLD' | 'SELL';
  expected_return_pct?: number;
  recommendation?: 'Buy' | 'Hold' | 'Sell';
  confidence?: number;
  confidence_pct?: number;
  stop_loss?: number;
  take_profit?: number;
  risk_reward_ratio?: number;
  current_atr?: number;
  signal_probabilities?: {
    Buy: number;
    Hold: number;
    Sell: number;
  };
  indicators?: {
    rsi14?: number;
    rsi7?: number;
    macd?: number;
    macd_signal?: number;
    macd_hist?: number;
    sma20?: number;
    ema20?: number;
    bb_upper?: number;
    bb_middle?: number;
    bb_lower?: number;
    atr?: number;
    natr?: number;
    stoch_k?: number;
    stoch_d?: number;
  };
  future_predictions?: FuturePredictionDay[];
  option_chain?: {
    pcr?: number;
    pcr_sentiment?: string;
    max_pain?: number;
    atm_strike?: number;
    total_call_oi?: number;
    total_put_oi?: number;
  };
  historical_data?: Array<{
    date: string;
    open: number;
    high: number;
    low: number;
    close: number;
    volume: number;
  }>;
  chart_data?: Array<{
    date: string;
    open: number;
    high: number;
    low: number;
    close: number;
    volume: number;
  }>;
  error?: string;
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

export interface PortfolioSummaryResponse {
  customer: {
    id: string;
    name: string;
    email: string;
  };
  holdings: Holding[];
  totalValue: number;
  totalCost: number;
  totalPnl: number;
  pnlPercent: number;
  segments: DonutSegment[];
}

export interface ProductItem {
  id: string | number;
  sku?: string;
  name: string;
  category: string;
  price: string;
  unit_price?: number;
  stock: number;
  status: string;
  quality_status?: 'approved' | 'review' | 'flagged';
  description?: string;
}

export interface OrderItem {
  id: string;
  order_number?: string;
  customer: string;
  product: string;
  quantity: number;
  total: string;
  status: string;
  date: string;
}

export interface BillItem {
  id: string;
  bill_number?: string;
  invoice_number?: string;
  company_name?: string;
  customer?: string;
  customer_name?: string;
  customer_email?: string;
  customer_phone?: string;
  customer_id?: string;
  store_id?: string;
  store_name?: string;
  request_type?: string;
  payment_purpose?: string;
  product_service?: string;
  quantity?: number;
  unit_price?: number | string;
  subtotal?: number | string;
  subtotal_display?: string;
  gst_rate?: number;
  gst?: number | string;
  gst_display?: string;
  gst_amount?: number | string;
  gst_amount_display?: string;
  cgst_amount?: number | string;
  cgst_amount_display?: string;
  sgst_amount?: number | string;
  sgst_amount_display?: string;
  total_amount?: number | string;
  total_amount_display?: string;
  amount?: string;
  description?: string;
  attachment?: string;
  requested_by?: string;
  approved_by?: string;
  paid_by?: string;
  paid_on?: string;
  rejection_reason?: string;
  status: 'requested' | 'unpaid' | 'pending' | 'approved' | 'paid' | 'rejected' | 'refunded' | string;
  status_display?: string;
  due_date?: string;
  notes?: string;
  date?: string;
  issued_on?: string;
  created_at?: string;
  receipt_url?: string;
  payment_id?: string;
  payment_method?: string;
  transaction_id?: string;
}

export interface PaymentItem {
  id: string;
  payment_id?: string;
  bill_id?: string;
  invoice_number?: string;
  customer_id?: string;
  customer_name?: string;
  customer_email?: string;
  customer_phone?: string;
  amount: number | string;
  amount_display?: string;
  payment_method: 'upi' | 'phonepe' | 'gpay' | 'paytm' | 'debit_card' | 'credit_card' | 'net_banking' | 'cash' | string;
  payment_method_display?: string;
  upi_id?: string;
  bank_name?: string;
  transaction_id?: string;
  status: 'unpaid' | 'pending' | 'approved' | 'paid' | 'rejected' | 'refunded' | string;
  status_display?: string;
  approved_by?: string;
  approved_at?: string;
  rejection_reason?: string;
  refund_reason?: string;
  proof_of_payment?: string;
  receipt_url?: string;
  paid_at?: string;
  created_at?: string;
}

export interface PaymentAnalytics {
  total_revenue: number;
  total_revenue_display: string;
  today_collection: number;
  today_collection_display: string;
  pending_count: number;
  paid_count: number;
  rejected_count: number;
  refunded_count: number;
  total_bills: number;
  unpaid_bills: number;
}

export interface StoreItem {
  id: string | number;
  store_id?: string;
  name: string;
  location: string;
  address?: string;
  manager: string;
  manager_id?: string;
  manager_name?: string;
  owner?: string;
  email?: string;
  phone?: string;
  status: string;
  created_at?: string;
  updated_at?: string;
}

export interface UserAccountItem {
  id: string | number;
  name: string;
  email: string;
  role: string;
  status: string;
  phone?: string;
  created_at?: string;
  approved_by?: string;
  approved_at?: string;
  is_active?: boolean;
}
