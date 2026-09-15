import { DashboardLink, DemoUser, Holding, MarketStock, TrendPoint, UserRole } from './auth';

export const DEMO_USERS: DemoUser[] = [
  { email: 'superadmin@example.com', phone: '+919800000001', password: 'superadmin123', name: 'Super Admin User', role: 'super admin' },
  { email: 'superuser@example.com', phone: '+919800000002', password: 'superuser123', name: 'Super User', role: 'super user' },
  { email: 'agent@example.com', phone: '+919800000003', password: 'agent123', name: 'Agent User', role: 'agent' },
  { email: 'customer@example.com', phone: '+919800000004', password: 'customer123', name: 'Customer User', role: 'customer' },
];

export const NAV_LINKS: Record<UserRole, DashboardLink[]> = {
  'super admin': [
    { path: '/dashboard', label: 'Dashboard', exact: true },
    { path: '/dashboard/users', label: 'Manage Users & Full Application' },
    { path: '/dashboard/customers', label: 'Manage Customer' },
    { path: '/dashboard/stocks', label: 'Manage Stock' },
    { path: '/dashboard/products', label: 'Manage Product Quality' },
    { path: '/dashboard/orders', label: 'Approve Orders' },
    { path: '/dashboard/bills', label: 'Manage Bill' },
    { path: '/dashboard/stores', label: 'Manage Store' },
  ],
  'super user': [
    { path: '/dashboard', label: 'Dashboard', exact: true },
    { path: '/dashboard/users', label: 'Agent Approvals' },
    { path: '/dashboard/stocks', label: 'Manage Stock' },
    { path: '/dashboard/products', label: 'Manage Product Quality' },
    { path: '/dashboard/orders', label: 'Approve Orders' },
    { path: '/dashboard/bills', label: 'Manage Bill' },
    { path: '/dashboard/stores', label: 'Manage Store' },
    { path: '/dashboard/customers', label: 'Manage Customer' },
  ],
  agent: [
    { path: '/dashboard', label: 'Dashboard', exact: true },
    { path: '/dashboard/stocks', label: 'Update Stocks' },
    { path: '/dashboard/products', label: 'Add Products' },
    { path: '/dashboard/bills', label: 'Create Bills' },
    { path: '/dashboard/stores', label: 'Manage Store' },
  ],
  customer: [
    { path: '/dashboard', label: 'Dashboard', exact: true },
    { path: '/dashboard/search', label: 'Search Products' },
    { path: '/dashboard/recommendations', label: 'AI Recommendations' },
    { path: '/dashboard/portfolio', label: 'My Portfolio' },
    { path: '/dashboard/orders', label: 'Create Orders' },
    { path: '/dashboard/payments', label: 'Make Payments' },
  ],
};

export const HOME_FEATURES = [
  { title: 'NSE & BSE Real-Time Feed', description: 'Live tracking of premier Indian equities, NIFTY 50, BANK NIFTY, and INDIA VIX index volatility.' },
  { title: 'StockFusion Deep Learning', description: 'Multi-task deep neural network predicting 5-day price trajectories and Buy / Sell / Hold classifications.' },
  { title: 'Live Option Chain Analytics', description: 'Real-time Put-Call Ratio (PCR), Max Pain, ATM strikes, and 21-strike CE/PE open interest distribution.' },
  { title: 'Role-Based Dashboards', description: 'Exclusive workflows mapped for Super Admin, Super User, Operational Agents, and Retail Customers.' },
  { title: 'Portfolio Risk Management', description: 'Live P&L tracking, asset allocation breakdown, and institutional-grade portfolio rebalancing.' },
  { title: 'MongoDB Unified Backend', description: 'High-speed document storage for user portfolios, stock catalogs, orders, and real-time predictions.' },
];

export const HOME_STATS = [
  { value: '25K+', label: 'Active Traders' },
  { value: '500+', label: 'NSE Equities Tracked' },
  { value: '₹50Cr+', label: 'Portfolio Monitored' },
  { value: '99.98%', label: 'Feed Uptime' },
];

export const MARKET_TREND: TrendPoint[] = [
  { label: 'Jan', value: 21500 },
  { label: 'Feb', value: 21850 },
  { label: 'Mar', value: 22100 },
  { label: 'Apr', value: 22600 },
  { label: 'May', value: 22900 },
  { label: 'Jun', value: 23400 },
  { label: 'Jul', value: 24100 },
  { label: 'Aug', value: 24650 },
  { label: 'Sep', value: 25100 },
];

export const RECENT_STOCKS: MarketStock[] = [
  { symbol: 'RELIANCE.NS', name: 'Reliance Industries Ltd.', price: 2980.50, change: 1.84, exchange: 'NSE' },
  { symbol: 'TCS.NS', name: 'Tata Consultancy Services', price: 4120.00, change: -0.42, exchange: 'NSE' },
  { symbol: 'HDFCBANK.BO', name: 'HDFC Bank Ltd (BSE 500180)', price: 1644.90, change: 1.20, exchange: 'BSE' },
  { symbol: 'INFY.NS', name: 'Infosys Ltd.', price: 1872.40, change: 2.10, exchange: 'NSE' },
  { symbol: 'TATAMOTORS.BO', name: 'Tata Motors Ltd (BSE 500570)', price: 985.10, change: -1.20, exchange: 'BSE' },
];

export const SEARCH_STOCKS: MarketStock[] = [
  // NSE Equities
  { symbol: 'RELIANCE.NS', name: 'Reliance Industries Ltd', price: 2980.50, change: 1.84, sector: 'Energy & Petrochem', exchange: 'NSE', recommendation: 'Buy', volume: '12.5M' },
  { symbol: 'TCS.NS', name: 'Tata Consultancy Services', price: 4120.00, change: -0.42, sector: 'IT Services', exchange: 'NSE', recommendation: 'Hold', volume: '3.2M' },
  { symbol: 'HDFCBANK.NS', name: 'HDFC Bank Ltd', price: 1645.30, change: 1.25, sector: 'Banking & Finance', exchange: 'NSE', recommendation: 'Buy', volume: '18.0M' },
  { symbol: 'INFY.NS', name: 'Infosys Ltd', price: 1872.40, change: 2.10, sector: 'IT Services', exchange: 'NSE', recommendation: 'Buy', volume: '7.8M' },
  { symbol: 'ICICIBANK.NS', name: 'ICICI Bank Ltd', price: 1215.80, change: 0.95, sector: 'Banking & Finance', exchange: 'NSE', recommendation: 'Buy', volume: '14.2M' },
  { symbol: 'SBIN.NS', name: 'State Bank of India', price: 812.40, change: -0.65, sector: 'Public Banking', exchange: 'NSE', recommendation: 'Sell', volume: '11.0M' },
  { symbol: 'BHARTIARTL.NS', name: 'Bharti Airtel Ltd', price: 1540.20, change: 1.70, sector: 'Telecom', exchange: 'NSE', recommendation: 'Buy', volume: '6.2M' },
  { symbol: 'ITC.NS', name: 'ITC Ltd', price: 485.30, change: -0.30, sector: 'FMCG & Consumer', exchange: 'NSE', recommendation: 'Sell', volume: '8.4M' },
  { symbol: 'LT.NS', name: 'Larsen & Toubro Ltd', price: 3560.00, change: 1.75, sector: 'Infrastructure', exchange: 'NSE', recommendation: 'Buy', volume: '2.8M' },
  { symbol: 'BAJFINANCE.NS', name: 'Bajaj Finance Ltd', price: 6940.00, change: -1.20, sector: 'Financial Services', exchange: 'NSE', recommendation: 'Sell', volume: '1.5M' },
  { symbol: 'TATAMOTORS.NS', name: 'Tata Motors Ltd', price: 985.60, change: -1.15, sector: 'Automobile', exchange: 'NSE', recommendation: 'Buy', volume: '9.5M' },
  { symbol: 'MARUTI.NS', name: 'Maruti Suzuki India Ltd', price: 12450.00, change: 0.80, sector: 'Automobile', exchange: 'NSE', recommendation: 'Hold', volume: '0.8M' },
  { symbol: 'SUNPHARMA.NS', name: 'Sun Pharmaceutical Industries', price: 1780.00, change: 1.40, sector: 'Pharma & Healthcare', exchange: 'NSE', recommendation: 'Buy', volume: '2.1M' },
  { symbol: 'TITAN.NS', name: 'Titan Company Ltd', price: 3620.00, change: 0.60, sector: 'Consumer Goods', exchange: 'NSE', recommendation: 'Buy', volume: '1.1M' },
  { symbol: 'HINDUNILVR.NS', name: 'Hindustan Unilever Ltd', price: 2680.00, change: -0.25, sector: 'FMCG & Consumer', exchange: 'NSE', recommendation: 'Hold', volume: '2.4M' },
  { symbol: 'AXISBANK.NS', name: 'Axis Bank Ltd', price: 1180.00, change: 0.45, sector: 'Banking & Finance', exchange: 'NSE', recommendation: 'Buy', volume: '7.6M' },
  { symbol: 'KOTAKBANK.NS', name: 'Kotak Mahindra Bank Ltd', price: 1760.00, change: -0.10, sector: 'Banking & Finance', exchange: 'NSE', recommendation: 'Hold', volume: '3.9M' },
  { symbol: 'WIPRO.NS', name: 'Wipro Ltd', price: 525.00, change: -0.85, sector: 'IT Services', exchange: 'NSE', recommendation: 'Sell', volume: '5.3M' },
  { symbol: 'NTPC.NS', name: 'NTPC Ltd', price: 395.00, change: 2.05, sector: 'Power & Utilities', exchange: 'NSE', recommendation: 'Buy', volume: '8.8M' },
  { symbol: 'TATASTEEL.NS', name: 'Tata Steel Ltd', price: 152.00, change: -0.75, sector: 'Metals & Mining', exchange: 'NSE', recommendation: 'Sell', volume: '22.0M' },
  { symbol: 'POWERGRID.NS', name: 'Power Grid Corp of India', price: 328.00, change: 0.35, sector: 'Power Infrastructure', exchange: 'NSE', recommendation: 'Hold', volume: '6.7M' },
  { symbol: 'ONGC.NS', name: 'Oil & Natural Gas Corp', price: 295.00, change: 1.30, sector: 'Energy & Oil', exchange: 'NSE', recommendation: 'Buy', volume: '15.4M' },
  { symbol: 'COALINDIA.NS', name: 'Coal India Ltd', price: 492.00, change: 0.90, sector: 'Mining & Minerals', exchange: 'NSE', recommendation: 'Hold', volume: '7.2M' },
  { symbol: 'ASIANPAINT.NS', name: 'Asian Paints Ltd', price: 3150.00, change: -0.50, sector: 'Consumer Paints', exchange: 'NSE', recommendation: 'Sell', volume: '1.3M' },
  { symbol: 'ULTRACEMCO.NS', name: 'UltraTech Cement Ltd', price: 11200.00, change: 1.65, sector: 'Cement & Materials', exchange: 'NSE', recommendation: 'Buy', volume: '0.4M' },

  // BSE Equities
  { symbol: 'RELIANCE.BO', name: 'Reliance Industries Ltd (BSE 500325)', price: 2979.80, change: 1.81, sector: 'Energy & Petrochem', exchange: 'BSE', recommendation: 'Buy', volume: '1.2M' },
  { symbol: 'TCS.BO', name: 'Tata Consultancy Services (BSE 532540)', price: 4118.50, change: -0.45, sector: 'IT Services', exchange: 'BSE', recommendation: 'Hold', volume: '0.5M' },
  { symbol: 'HDFCBANK.BO', name: 'HDFC Bank Ltd (BSE 500180)', price: 1644.90, change: 1.20, sector: 'Banking & Finance', exchange: 'BSE', recommendation: 'Buy', volume: '2.1M' },
  { symbol: 'INFY.BO', name: 'Infosys Ltd (BSE 500209)', price: 1871.80, change: 2.05, sector: 'IT Services', exchange: 'BSE', recommendation: 'Buy', volume: '0.9M' },
  { symbol: 'ICICIBANK.BO', name: 'ICICI Bank Ltd (BSE 532174)', price: 1215.10, change: 0.90, sector: 'Banking & Finance', exchange: 'BSE', recommendation: 'Buy', volume: '1.5M' },
  { symbol: 'SBIN.BO', name: 'State Bank of India (BSE 500112)', price: 811.90, change: -0.70, sector: 'Public Banking', exchange: 'BSE', recommendation: 'Hold', volume: '1.8M' },
  { symbol: 'TATAMOTORS.BO', name: 'Tata Motors Ltd (BSE 500570)', price: 985.10, change: -1.20, sector: 'Automobile', exchange: 'BSE', recommendation: 'Buy', volume: '1.4M' },
  { symbol: 'ITC.BO', name: 'ITC Ltd (BSE 500875)', price: 485.10, change: -0.35, sector: 'FMCG & Consumer', exchange: 'BSE', recommendation: 'Hold', volume: '1.1M' },
  { symbol: 'LT.BO', name: 'Larsen & Toubro Ltd (BSE 500510)', price: 3558.00, change: 1.70, sector: 'Infrastructure', exchange: 'BSE', recommendation: 'Buy', volume: '0.4M' },
  { symbol: 'BAJFINANCE.BO', name: 'Bajaj Finance Ltd (BSE 500034)', price: 6938.00, change: -1.25, sector: 'Financial Services', exchange: 'BSE', recommendation: 'Hold', volume: '0.3M' },
];

export const HOLDINGS: Holding[] = [
  { symbol: 'RELIANCE.NS', name: 'Reliance Industries', shares: 50, avgPrice: 2850.0, currentPrice: 2980.50, allocation: 35, exchange: 'NSE' },
  { symbol: 'TCS.NS', name: 'Tata Consultancy', shares: 25, avgPrice: 3950.0, currentPrice: 4120.00, allocation: 28, exchange: 'NSE' },
  { symbol: 'HDFCBANK.BO', name: 'HDFC Bank (BSE)', shares: 80, avgPrice: 1580.0, currentPrice: 1644.90, allocation: 22, exchange: 'BSE' },
  { symbol: 'INFY.NS', name: 'Infosys Ltd.', shares: 40, avgPrice: 1750.0, currentPrice: 1872.40, allocation: 15, exchange: 'NSE' },
];

export const USER_ACCOUNTS = [
  { id: 1, name: 'John Smith', email: 'john@example.com', role: 'super admin', status: 'Active' },
  { id: 2, name: 'Sarah Connor', email: 'sarah@example.com', role: 'super user', status: 'Active' },
  { id: 3, name: 'Mike Johnson', email: 'mike@example.com', role: 'customer', status: 'Active' },
  { id: 4, name: 'Emily Davis', email: 'emily@example.com', role: 'customer', status: 'Inactive' },
  { id: 5, name: 'Robert Wilson', email: 'robert@example.com', role: 'agent', status: 'Active' },
] as const;

export const PRODUCTS = [
  { id: 1, name: 'Nippon India Gold BeES ETF', category: 'Commodities ETF', price: '₹72.50', stock: 5000, status: 'In Stock' },
  { id: 2, name: 'Nippon India Nifty 50 BeES', category: 'Index ETF', price: '₹265.20', stock: 10000, status: 'In Stock' },
  { id: 3, name: 'SBI Sovereign Gold Bond (SGB)', category: 'Government Bonds', price: '₹6,850.00', stock: 250, status: 'Low Stock' },
  { id: 4, name: 'Mirae Asset Nifty Bank ETF', category: 'Sectoral ETF', price: '₹518.00', stock: 1500, status: 'In Stock' },
] as const;

export const STOCK_MANAGEMENT = [
  { symbol: 'RELIANCE.NS', name: 'Reliance Industries Ltd.', price: 2980.50, change: 1.84, volume: '8.4M', status: 'Active', exchange: 'NSE' },
  { symbol: 'TCS.NS', name: 'Tata Consultancy Services', price: 4120.00, change: -0.42, volume: '2.1M', status: 'Active', exchange: 'NSE' },
  { symbol: 'HDFCBANK.BO', name: 'HDFC Bank Ltd (BSE 500180)', price: 1644.90, change: 1.20, volume: '2.1M', status: 'Active', exchange: 'BSE' },
  { symbol: 'INFY.NS', name: 'Infosys Ltd.', price: 1872.40, change: 2.10, volume: '6.5M', status: 'Active', exchange: 'NSE' },
  { symbol: 'TATAMOTORS.BO', name: 'Tata Motors Ltd (BSE 500570)', price: 985.10, change: -1.20, volume: '1.4M', status: 'Active', exchange: 'BSE' },
  { symbol: 'SBIN.NS', name: 'State Bank of India', price: 812.40, change: -0.65, volume: '11.0M', status: 'Active', exchange: 'NSE' },
  { symbol: 'ITC.BO', name: 'ITC Ltd (BSE 500875)', price: 485.10, change: -0.35, volume: '1.1M', status: 'Active', exchange: 'BSE' },
] as const;

export const ORDERS = [
  { id: 'ORD-001', customer: 'Mike Johnson', product: 'Nippon India Gold BeES ETF', quantity: 100, total: '₹7,250.00', status: 'Completed', date: '2026-03-18' },
  { id: 'ORD-002', customer: 'Emily Davis', product: 'Nippon India Nifty 50 BeES', quantity: 50, total: '₹13,260.00', status: 'Pending', date: '2026-03-19' },
  { id: 'ORD-003', customer: 'Robert Wilson', product: 'SBI Sovereign Gold Bond', quantity: 5, total: '₹34,250.00', status: 'Processing', date: '2026-03-19' },
  { id: 'ORD-004', customer: 'Jane Doe', product: 'Mirae Asset Nifty Bank ETF', quantity: 30, total: '₹15,540.00', status: 'Cancelled', date: '2026-03-17' },
] as const;

export const BILLS = [
  { id: 'BILL-001', customer: 'Mike Johnson', amount: '₹7,250.00', status: 'Paid', date: '2026-03-15' },
  { id: 'BILL-002', customer: 'Emily Davis', amount: '₹13,260.00', status: 'Pending', date: '2026-03-18' },
  { id: 'BILL-003', customer: 'Robert Wilson', amount: '₹34,250.00', status: 'Overdue', date: '2026-03-10' },
  { id: 'BILL-004', customer: 'Jane Doe', amount: '₹15,540.00', status: 'Paid', date: '2026-03-12' },
] as const;

export const STORES = [
  { id: 1, name: 'BKC Financial Center', location: 'Bandra Kurla Complex, Mumbai', manager: 'Rajesh Sharma', status: 'Active' },
  { id: 2, name: 'Connaught Place Branch', location: 'Barakhamba Road, New Delhi', manager: 'Pooja Verma', status: 'Active' },
  { id: 3, name: 'Tech Corridor Hub', location: 'Electronic City, Bengaluru', manager: 'Arun Nair', status: 'Active' },
] as const;
