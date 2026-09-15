import { CommonModule } from '@angular/common';
import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { AuthService } from '../../auth/auth-module';
import { BILLS } from '../../auth/demo-data';
import { BillItem, BillingApi, PaymentAnalytics, PaymentItem, StoreApi, StoreItem } from '../../core/api';

@Component({
  selector: 'app-bills',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './bills.html',
  styleUrls: ['./bills.css'],
})
export class BillsComponent implements OnInit {
  readonly auth = inject(AuthService);
  private readonly billingApi = inject(BillingApi);
  private readonly storeApi = inject(StoreApi);

  // Tab & Filter state
  readonly activeTab = signal<'company_bills' | 'customer_bills' | 'payments' | 'analytics'>('company_bills');
  readonly selectedStatusFilter = signal<string>('all');
  readonly selectedStoreFilter = signal<string>('all');
  readonly selectedCategoryFilter = signal<string>('all');
  readonly searchTerm = signal<string>('');
  readonly showAll = signal<boolean>(false);
  readonly initialLimit = 8;

  // Data signals
  readonly apiBills = signal<BillItem[]>([]);
  readonly apiPayments = signal<PaymentItem[]>([]);
  readonly analyticsData = signal<PaymentAnalytics | null>(null);
  readonly stores = signal<StoreItem[]>([]);
  readonly isLoading = signal<boolean>(false);
  readonly actionLoading = signal<boolean>(false);

  // Notifications
  readonly notificationMsg = signal<string>('');
  readonly notificationType = signal<'success' | 'error'>('success');

  // Modals state
  readonly showCreateCompanyBillModal = signal<boolean>(false);
  readonly showCreateBillModal = signal<boolean>(false);
  readonly showPayModal = signal<boolean>(false);
  readonly showMarkPaidModal = signal<boolean>(false);
  readonly showRejectBillModal = signal<boolean>(false);
  readonly showRejectModal = signal<boolean>(false);
  readonly showRefundModal = signal<boolean>(false);
  readonly showReceiptModal = signal<boolean>(false);

  // Selected item targets
  readonly selectedBillToPay = signal<BillItem | null>(null);
  readonly selectedBillToMarkPaid = signal<BillItem | null>(null);
  readonly selectedBillToReject = signal<BillItem | null>(null);
  readonly selectedPaymentToAction = signal<PaymentItem | null>(null);
  readonly selectedReceiptPayment = signal<PaymentItem | null>(null);
  readonly selectedReceiptBill = signal<BillItem | null>(null);

  // Rejection & Refund reason
  readonly rejectionReason = signal<string>('');
  readonly billRejectionReason = signal<string>('');
  readonly refundReason = signal<string>('');

  // Mark Paid form state (Super Admin exclusive)
  readonly paidPaymentMethod = signal<string>('Corporate Escrow / RTGS');
  readonly paidTxnId = signal<string>('');
  readonly paidNotes = signal<string>('Disbursed via Corporate Treasury Bank Account');

  // Company Bill Request Form state
  readonly reqCompanyName = signal<string>('EquityEdge Technologies Pvt. Ltd.');
  readonly reqStoreId = signal<string>('STR-001');
  readonly reqStoreName = signal<string>('EquityEdge Mumbai Flagship Hub');
  readonly reqType = signal<string>('Store Rent');
  readonly reqPurpose = signal<string>('');
  readonly reqAmount = signal<number>(50000);
  readonly reqDueDate = signal<string>(this.getDefaultDueDate());
  readonly reqDescription = signal<string>('');
  readonly reqAttachment = signal<string>('');
  readonly reqAttachmentName = signal<string>('');
  readonly reqRequestedBy = signal<string>('');

  // 10 Company Operational Expense Types
  readonly requestTypes: string[] = [
    'Store Rent',
    'Electricity Bill',
    'Internet Bill',
    'Water Bill',
    'Maintenance',
    'Office Supplies',
    'Equipment Purchase',
    'Staff Expense',
    'Marketing Expense',
    'Other',
  ];

  // Payment form state
  readonly selectedPaymentMethod = signal<string>('upi');
  readonly upiApp = signal<string>('phonepe');
  readonly upiId = signal<string>('rahul@oksbi');
  readonly bankName = signal<string>('State Bank of India');
  readonly cardNumber = signal<string>('4532 8901 2345 6789');
  readonly cardExpiry = signal<string>('12/28');
  readonly cardCvv = signal<string>('821');

  // Create bill form state
  readonly newBillCustomerName = signal<string>('Rahul Sharma');
  readonly newBillCustomerEmail = signal<string>('rahul.sharma@example.in');
  readonly newBillCustomerPhone = signal<string>('+91 98201 12345');
  readonly newBillStoreId = signal<string>('');
  readonly newBillProduct = signal<string>('Alpha Quantitative Model License');
  readonly newBillQuantity = signal<number>(1);
  readonly newBillUnitPrice = signal<number>(5000);
  readonly newBillNotes = signal<string>('Quarterly algorithmic trading terminal subscription');
  readonly newBillDueDate = signal<string>(this.getDefaultDueDate());

  // Popular Indian UPI demo accounts
  readonly popularUpiIds = [
    { label: 'rahul@oksbi', name: 'Rahul Sharma (SBI)' },
    { label: 'priya@okaxis', name: 'Priya Verma (Axis)' },
    { label: 'amit@ybl', name: 'Amit Patel (Yes/PhonePe)' },
    { label: 'vikram@icici', name: 'Vikram Malhotra (ICICI)' },
    { label: 'sneha@paytm', name: 'Sneha Rao (Paytm)' },
  ];

  // Indian Bank options
  readonly indianBanks = [
    'State Bank of India',
    'HDFC Bank',
    'ICICI Bank',
    'Axis Bank',
    'Kotak Mahindra Bank',
    'Punjab National Bank',
    'Bank of Baroda',
  ];

  // Products & Services options
  readonly productOptions = [
    { name: 'Alpha Quantitative Model License', price: 5000 },
    { name: 'Portfolio Advisory & Execution', price: 12000 },
    { name: 'Algorithmic Risk Terminal Access', price: 25000 },
    { name: 'Premium Equity Research Subscription', price: 3500 },
    { name: 'Options Confluence Strategy Suite', price: 18000 },
  ];

  // Dynamically computed GST for Company Bill Request
  readonly computedReqGst = computed(() => {
    const amt = Math.max(0, Number(this.reqAmount()) || 0);
    return Math.round(amt * 0.18 * 100) / 100;
  });

  readonly computedReqTotal = computed(() => {
    const amt = Math.max(0, Number(this.reqAmount()) || 0);
    return Math.round((amt + this.computedReqGst()) * 100) / 100;
  });

  // Dynamically computed GST breakdown for Bill Creation
  readonly computedSubtotal = computed(() => {
    const qty = Math.max(1, Number(this.newBillQuantity()) || 1);
    const unitPrice = Math.max(0, Number(this.newBillUnitPrice()) || 0);
    return Math.round(qty * unitPrice * 100) / 100;
  });

  readonly computedCgst = computed(() => {
    return Math.round(this.computedSubtotal() * 0.09 * 100) / 100;
  });

  readonly computedSgst = computed(() => {
    return Math.round(this.computedSubtotal() * 0.09 * 100) / 100;
  });

  readonly computedGst = computed(() => {
    return Math.round((this.computedCgst() + this.computedSgst()) * 100) / 100;
  });

  readonly computedGrandTotal = computed(() => {
    return Math.round((this.computedSubtotal() + this.computedGst()) * 100) / 100;
  });

  ngOnInit(): void {
    if (this.isCustomer) {
      this.activeTab.set('customer_bills');
    } else {
      this.activeTab.set('company_bills');
    }
    this.initDefaultRequester();
    this.loadData();
    this.loadStores();
  }

  initDefaultRequester(): void {
    const user = this.auth.user;
    if (user) {
      this.reqRequestedBy.set(user.name || 'Operational Staff');
    }
  }

  // Role permissions
  get userRole(): string {
    return (this.auth.user?.role || '').toLowerCase();
  }

  get isCustomer(): boolean {
    return this.userRole === 'customer' || this.userRole === 'retail customer';
  }

  get isAgent(): boolean {
    return this.userRole === 'agent' || this.userRole === 'operational agent';
  }

  get isSuperUser(): boolean {
    return this.userRole === 'super user';
  }

  get isSuperAdmin(): boolean {
    return this.userRole === 'super admin';
  }

  get isApprover(): boolean {
    return this.isSuperAdmin || this.isSuperUser;
  }

  get canCreateBill(): boolean {
    return this.isAgent || this.isApprover;
  }

  get title(): string {
    if (this.isCustomer) return 'Invoices & Payments';
    if (this.isAgent) return 'Company Operational Expenses & Billing';
    return 'Company Bill Requests & Payment Approval System';
  }

  get subtitle(): string {
    if (this.isCustomer) {
      return 'Track invoices, complete payments via UPI / Cards / Net Banking, and download Indian GST tax receipts.';
    }
    if (this.isAgent) {
      return 'Create and track company operational expense requests (Rent, Electricity, Maintenance, Supplies) across store hubs.';
    }
    return 'Manage branch operational bills, verify expense requests, approve disbursements, and issue corporate payment vouchers.';
  }

  get buttonLabel(): string {
    if (this.isCustomer) return 'Pay Outstanding Bill';
    if (this.activeTab() === 'company_bills') return 'Request Operational Expense';
    if (this.activeTab() === 'customer_bills') return 'Create Client Invoice';
    return 'New Bill Request';
  }

  // Data Loading
  loadData(): void {
    this.isLoading.set(true);
    this.loadBills();
    this.loadPayments();
    if (this.isApprover) {
      this.loadAnalytics();
    }
  }

  loadBills(): void {
    const fetch$ = this.isCustomer ? this.billingApi.getMyBills() : this.billingApi.getBills();
    fetch$.subscribe({
      next: (data) => {
        this.isLoading.set(false);
        if (data?.length) {
          this.apiBills.set(data);
        }
      },
      error: () => {
        this.isLoading.set(false);
      },
    });
  }

  loadPayments(): void {
    this.billingApi.getPayments().subscribe({
      next: (data) => {
        if (data) {
          this.apiPayments.set(data);
        }
      },
      error: () => {},
    });
  }

  loadAnalytics(): void {
    this.billingApi.getPaymentAnalytics().subscribe({
      next: (data) => {
        if (data) {
          this.analyticsData.set(data);
        }
      },
      error: () => {},
    });
  }

  loadStores(): void {
    this.storeApi.getStores().subscribe({
      next: (stores) => {
        this.stores.set(stores || []);
        if (stores?.length && !this.newBillStoreId()) {
          this.newBillStoreId.set(String(stores[0].id));
        }
      },
      error: () => {},
    });
  }

  // Company Operational Bills list & filtering
  get companyBills(): BillItem[] {
    const list = this.apiBills().filter((b) => !!b.request_type || !!b.company_name);
    const statusFilter = this.selectedStatusFilter().toLowerCase();
    const storeFilter = this.selectedStoreFilter();
    const categoryFilter = this.selectedCategoryFilter();
    const search = this.searchTerm().trim().toLowerCase();

    return list.filter((b) => {
      const matchStatus = statusFilter === 'all' || (b.status && b.status.toLowerCase() === statusFilter);
      const matchStore = storeFilter === 'all' || b.store_name === storeFilter || b.store_id === storeFilter;
      const matchCategory = categoryFilter === 'all' || b.request_type === categoryFilter;
      const matchSearch =
        !search ||
        (b.invoice_number && b.invoice_number.toLowerCase().includes(search)) ||
        (b.bill_number && b.bill_number.toLowerCase().includes(search)) ||
        (b.company_name && b.company_name.toLowerCase().includes(search)) ||
        (b.store_name && b.store_name.toLowerCase().includes(search)) ||
        (b.request_type && b.request_type.toLowerCase().includes(search)) ||
        (b.payment_purpose && b.payment_purpose.toLowerCase().includes(search)) ||
        (b.requested_by && b.requested_by.toLowerCase().includes(search));
      return matchStatus && matchStore && matchCategory && matchSearch;
    });
  }

  get visibleCompanyBills(): BillItem[] {
    return this.showAll() ? this.companyBills : this.companyBills.slice(0, this.initialLimit);
  }

  // Customer Invoices list & filtering
  get customerBills(): BillItem[] {
    const list = (this.apiBills().length ? this.apiBills() : (BILLS as unknown as BillItem[])).filter(
      (b) => !b.request_type && !b.company_name
    );
    const filter = this.selectedStatusFilter().toLowerCase();
    const search = this.searchTerm().trim().toLowerCase();

    return list.filter((b) => {
      const matchStatus = filter === 'all' || (b.status && b.status.toLowerCase() === filter);
      const matchSearch =
        !search ||
        (b.invoice_number && b.invoice_number.toLowerCase().includes(search)) ||
        (b.bill_number && b.bill_number.toLowerCase().includes(search)) ||
        (b.customer && b.customer.toLowerCase().includes(search)) ||
        (b.customer_name && b.customer_name.toLowerCase().includes(search)) ||
        (b.product_service && b.product_service.toLowerCase().includes(search));
      return matchStatus && matchSearch;
    });
  }

  get bills(): BillItem[] {
    return this.customerBills;
  }

  get visibleBills(): BillItem[] {
    return this.showAll() ? this.bills : this.bills.slice(0, this.initialLimit);
  }

  // Company Bill Request KPI metrics (5-stage status badges)
  get companyBillKpi() {
    const all = this.apiBills().filter((b) => !!b.request_type || !!b.company_name);
    const requested = all.filter((b) => (b.status || '').toLowerCase() === 'requested');
    const pending = all.filter((b) => (b.status || '').toLowerCase() === 'pending');
    const approved = all.filter((b) => (b.status || '').toLowerCase() === 'approved');
    const paid = all.filter((b) => (b.status || '').toLowerCase() === 'paid');
    const rejected = all.filter((b) => (b.status || '').toLowerCase() === 'rejected');

    const sumAmount = (list: BillItem[]) =>
      list.reduce((acc, item) => acc + (Number(item.total_amount) || this.parseCurrency(item.amount || '0')), 0);

    return {
      totalCount: all.length,
      totalAmount: `₹${sumAmount(all).toLocaleString('en-IN', { minimumFractionDigits: 2 })}`,
      requestedCount: requested.length,
      requestedTotal: `₹${sumAmount(requested).toLocaleString('en-IN', { minimumFractionDigits: 2 })}`,
      pendingCount: pending.length,
      pendingTotal: `₹${sumAmount(pending).toLocaleString('en-IN', { minimumFractionDigits: 2 })}`,
      approvedCount: approved.length,
      approvedTotal: `₹${sumAmount(approved).toLocaleString('en-IN', { minimumFractionDigits: 2 })}`,
      paidCount: paid.length,
      paidTotal: `₹${sumAmount(paid).toLocaleString('en-IN', { minimumFractionDigits: 2 })}`,
      rejectedCount: rejected.length,
      rejectedTotal: `₹${sumAmount(rejected).toLocaleString('en-IN', { minimumFractionDigits: 2 })}`,
    };
  }

  // Store selection helper
  onStoreSelect(storeId: string): void {
    this.reqStoreId.set(storeId);
    const s = this.stores().find((st) => String(st.id) === String(storeId));
    if (s) {
      this.reqStoreName.set(s.name);
    }
  }

  // Attachment proof file selection
  onAttachmentSelected(event: Event): void {
    const target = event.target as HTMLInputElement;
    if (target?.files?.length) {
      const file = target.files[0];
      this.reqAttachmentName.set(file.name);
      const reader = new FileReader();
      reader.onload = () => {
        this.reqAttachment.set(reader.result as string);
      };
      reader.readAsDataURL(file);
    }
  }

  removeAttachment(): void {
    this.reqAttachment.set('');
    this.reqAttachmentName.set('');
  }

  // Company Bill Request modal controls
  openCreateCompanyBillModal(): void {
    this.notificationMsg.set('');
    this.reqCompanyName.set('EquityEdge Technologies Pvt. Ltd.');
    if (this.stores().length) {
      this.reqStoreId.set(String(this.stores()[0].id));
      this.reqStoreName.set(this.stores()[0].name);
    }
    this.reqType.set('Store Rent');
    this.reqPurpose.set('');
    this.reqAmount.set(50000);
    this.reqDueDate.set(this.getDefaultDueDate());
    this.reqDescription.set('');
    this.reqAttachment.set('');
    this.reqAttachmentName.set('');
    this.initDefaultRequester();
    this.showCreateCompanyBillModal.set(true);
  }

  closeCreateCompanyBillModal(): void {
    this.showCreateCompanyBillModal.set(false);
  }

  // Payments list & filtering
  get payments(): PaymentItem[] {
    const list = this.apiPayments();
    const filter = this.selectedStatusFilter().toLowerCase();
    const search = this.searchTerm().trim().toLowerCase();

    return list.filter((p) => {
      const matchStatus = filter === 'all' || (p.status && p.status.toLowerCase() === filter);
      const matchSearch =
        !search ||
        (p.payment_id && p.payment_id.toLowerCase().includes(search)) ||
        (p.invoice_number && p.invoice_number.toLowerCase().includes(search)) ||
        (p.customer_name && p.customer_name.toLowerCase().includes(search)) ||
        (p.transaction_id && p.transaction_id.toLowerCase().includes(search)) ||
        (p.upi_id && p.upi_id.toLowerCase().includes(search));
      return matchStatus && matchSearch;
    });
  }

  get visiblePayments(): PaymentItem[] {
    return this.showAll() ? this.payments : this.payments.slice(0, this.initialLimit);
  }

  toggleExpand(): void {
    this.showAll.update((v) => !v);
  }

  // Customer Summary KPIs
  get customerSummary() {
    const bills = this.apiBills().filter((b) => !b.request_type && !b.company_name);
    let totalInvoiced = 0;
    let paidAmount = 0;
    let pendingAmount = 0;
    let unpaidAmount = 0;

    for (const b of bills) {
      const val = Number(b.total_amount) || this.parseCurrency(b.amount || '0');
      totalInvoiced += val;
      const st = (b.status || '').toLowerCase();
      if (st === 'paid') {
        paidAmount += val;
      } else if (st === 'pending' || st === 'approved') {
        pendingAmount += val;
      } else if (st === 'unpaid') {
        unpaidAmount += val;
      }
    }

    return {
      totalInvoiced: `₹${totalInvoiced.toLocaleString('en-IN', { minimumFractionDigits: 2 })}`,
      paidAmount: `₹${paidAmount.toLocaleString('en-IN', { minimumFractionDigits: 2 })}`,
      pendingAmount: `₹${pendingAmount.toLocaleString('en-IN', { minimumFractionDigits: 2 })}`,
      unpaidAmount: `₹${unpaidAmount.toLocaleString('en-IN', { minimumFractionDigits: 2 })}`,
      unpaidCount: bills.filter((b) => (b.status || '').toLowerCase() === 'unpaid').length,
      pendingCount: bills.filter((b) => ['pending', 'approved'].includes((b.status || '').toLowerCase())).length,
    };
  }

  private parseCurrency(val: string): number {
    const cleaned = val.replace(/[^0-9.]/g, '');
    return parseFloat(cleaned) || 0;
  }

  private getDefaultDueDate(): string {
    const d = new Date();
    d.setDate(d.getDate() + 15);
    return d.toISOString().split('T')[0];
  }

  onHeaderButtonClick(): void {
    if (this.isCustomer) {
      const unpaid = this.bills.find((b) => (b.status || '').toLowerCase() === 'unpaid');
      if (unpaid) {
        this.openPayModal(unpaid);
      } else {
        this.showNotification('You have no unpaid bills pending payment.', 'success');
      }
    } else if (this.activeTab() === 'customer_bills') {
      this.openCreateBillModal();
    } else {
      this.openCreateCompanyBillModal();
    }
  }

  // Product Selection helper in Create Bill
  onProductSelect(productName: string): void {
    this.newBillProduct.set(productName);
    const found = this.productOptions.find((p) => p.name === productName);
    if (found) {
      this.newBillUnitPrice.set(found.price);
    }
  }

  // Modal open / close
  openCreateBillModal(): void {
    this.notificationMsg.set('');
    this.showCreateBillModal.set(true);
  }

  closeCreateBillModal(): void {
    this.showCreateBillModal.set(false);
  }

  openPayModal(bill: BillItem): void {
    this.selectedBillToPay.set(bill);
    this.selectedPaymentMethod.set('upi');
    this.upiApp.set('phonepe');
    this.upiId.set('rahul@oksbi');
    this.showPayModal.set(true);
  }

  closePayModal(): void {
    this.showPayModal.set(false);
    this.selectedBillToPay.set(null);
  }

  openRejectModal(payment: PaymentItem): void {
    this.selectedPaymentToAction.set(payment);
    this.rejectionReason.set('UTR reference not verified in banking portal');
    this.showRejectModal.set(true);
  }

  closeRejectModal(): void {
    this.showRejectModal.set(false);
    this.selectedPaymentToAction.set(null);
    this.rejectionReason.set('');
  }

  openRefundModal(payment: PaymentItem): void {
    this.selectedPaymentToAction.set(payment);
    this.refundReason.set('Customer requested refund per 14-day policy');
    this.showRefundModal.set(true);
  }

  closeRefundModal(): void {
    this.showRefundModal.set(false);
    this.selectedPaymentToAction.set(null);
    this.refundReason.set('');
  }

  // In-App Receipt Modal
  openReceiptModal(item: BillItem | PaymentItem): void {
    if ('payment_id' in item && item.payment_id) {
      this.selectedReceiptPayment.set(item as PaymentItem);
      const matchingBill = this.apiBills().find(
        (b) => b.invoice_number === item.invoice_number || b.id === (item as PaymentItem).bill_id
      );
      this.selectedReceiptBill.set(matchingBill || null);
    } else {
      this.selectedReceiptBill.set(item as BillItem);
      const matchingPayment = this.apiPayments().find(
        (p) => p.invoice_number === (item as BillItem).invoice_number || p.bill_id === item.id
      );
      this.selectedReceiptPayment.set(matchingPayment || null);
    }
    this.showReceiptModal.set(true);
  }

  closeReceiptModal(): void {
    this.showReceiptModal.set(false);
    this.selectedReceiptPayment.set(null);
    this.selectedReceiptBill.set(null);
  }

  printReceipt(): void {
    window.print();
  }

  // Create Bill Action
  submitCreateBill(): void {
    const customerName = this.newBillCustomerName().trim();
    if (!customerName) {
      this.showNotification('Please enter customer full name.', 'error');
      return;
    }

    const unitPrice = Number(this.newBillUnitPrice());
    if (!unitPrice || unitPrice <= 0) {
      this.showNotification('Please specify a valid unit price.', 'error');
      return;
    }

    const payload = {
      customer_name: customerName,
      customer_email: this.newBillCustomerEmail().trim(),
      customer_phone: this.newBillCustomerPhone().trim(),
      store_id: this.newBillStoreId() || undefined,
      product_service: this.newBillProduct(),
      quantity: Number(this.newBillQuantity()) || 1,
      unit_price: unitPrice,
      gst_rate: 18,
      due_date: this.newBillDueDate(),
      notes: this.newBillNotes().trim(),
    };

    this.actionLoading.set(true);
    this.billingApi.createBill(payload).subscribe({
      next: (res) => {
        this.actionLoading.set(false);
        this.closeCreateBillModal();
        const inv = res?.invoice_number || res?.bill_number || 'INV';
        this.showNotification(`✓ Tax Invoice ${inv} generated successfully with 18% GST calculation!`, 'success');
        this.loadData();
      },
      error: (err) => {
        this.actionLoading.set(false);
        const errMsg = err?.error?.detail || 'Failed to generate tax invoice.';
        this.showNotification(errMsg, 'error');
      },
    });
  }

  // Pay Bill Action
  submitPayment(): void {
    const bill = this.selectedBillToPay();
    if (!bill) return;

    const method = this.selectedPaymentMethod();
    const invNumber = bill.invoice_number || bill.bill_number || bill.id;
    const amountVal = Number(bill.total_amount) || this.parseCurrency(bill.amount || '0');

    const payload: any = {
      bill_id: bill.id,
      invoice_number: invNumber,
      amount: amountVal,
      payment_method: method,
    };

    if (method === 'upi' || method === 'phonepe' || method === 'gpay' || method === 'paytm') {
      payload.upi_id = this.upiId().trim() || 'customer@oksbi';
      payload.transaction_id = `TXN-UPI-${Math.floor(1000000000 + Math.random() * 9000000000)}`;
    } else if (method === 'net_banking') {
      payload.bank_name = this.bankName();
      payload.transaction_id = `TXN-NET-${Math.floor(1000000000 + Math.random() * 9000000000)}`;
    } else if (method === 'debit_card' || method === 'credit_card') {
      payload.transaction_id = `TXN-CARD-${Math.floor(1000000000 + Math.random() * 9000000000)}`;
    }

    this.actionLoading.set(true);
    this.billingApi.submitPayment(payload).subscribe({
      next: (res) => {
        this.actionLoading.set(false);
        this.closePayModal();
        const pid = res?.payment_id || 'PAY';
        this.showNotification(
          `✓ Payment ${pid} submitted for ${bill.total_amount_display || bill.amount} via ${method.toUpperCase()}! Status: Pending Approval.`,
          'success'
        );
        this.loadData();
      },
      error: (err) => {
        this.actionLoading.set(false);
        const msg = err?.error?.detail || 'Payment submission failed. Please try again.';
        this.showNotification(msg, 'error');
      },
    });
  }

  // Approve Payment Action (Super User / Super Admin only)
  approvePayment(item: PaymentItem | BillItem): void {
    if (this.isAgent) {
      this.showNotification('Operational Agents are not permitted to approve payments.', 'error');
      return;
    }

    this.actionLoading.set(true);
    const isPayment = 'payment_id' in item && item.payment_id;
    const req$ = isPayment
      ? this.billingApi.approvePayment(item.id)
      : this.billingApi.approveBillPayment(item.id);

    req$.subscribe({
      next: () => {
        this.actionLoading.set(false);
        const ref = isPayment ? (item as PaymentItem).payment_id : (item as BillItem).invoice_number || item.id;
        this.showNotification(`✓ Payment ${ref} approved successfully! Invoice marked as Paid.`, 'success');
        this.loadData();
      },
      error: (err) => {
        this.actionLoading.set(false);
        const msg = err?.error?.detail || 'Failed to approve payment.';
        this.showNotification(msg, 'error');
      },
    });
  }

  // Reject Payment Action (Super User / Super Admin)
  confirmRejectPayment(): void {
    const payment = this.selectedPaymentToAction();
    if (!payment) return;

    const reason = this.rejectionReason().trim() || 'Payment details could not be verified.';
    this.actionLoading.set(true);
    this.billingApi.rejectPayment(payment.id, reason).subscribe({
      next: () => {
        this.actionLoading.set(false);
        this.closeRejectModal();
        this.showNotification(`✓ Payment ${payment.payment_id} rejected. Bill returned to Unpaid.`, 'success');
        this.loadData();
      },
      error: (err) => {
        this.actionLoading.set(false);
        const msg = err?.error?.detail || 'Failed to reject payment.';
        this.showNotification(msg, 'error');
      },
    });
  }

  // Refund Payment Action (Super Admin only)
  confirmRefundPayment(): void {
    const payment = this.selectedPaymentToAction();
    if (!payment) return;

    const reason = this.refundReason().trim() || 'Processed customer refund.';
    this.actionLoading.set(true);
    this.billingApi.refundPayment(payment.id, reason).subscribe({
      next: () => {
        this.actionLoading.set(false);
        this.closeRefundModal();
        this.showNotification(`✓ Payment ${payment.payment_id} marked as Refunded.`, 'success');
        this.loadData();
      },
      error: (err) => {
        this.actionLoading.set(false);
        const msg = err?.error?.detail || 'Failed to process refund.';
        this.showNotification(msg, 'error');
      },
    });
  }

  // PDF Receipt Download via API (Real ReportLab binary PDF)
  downloadReceiptPdf(item: BillItem | PaymentItem): void {
    this.actionLoading.set(true);
    const isPayment = 'payment_id' in item && item.payment_id;
    const download$ = isPayment
      ? this.billingApi.downloadPaymentReceipt(item.id)
      : this.billingApi.downloadBill((item as BillItem).invoice_number || item.id);

    download$.subscribe({
      next: (blob: Blob) => {
        this.actionLoading.set(false);
        const ref = isPayment
          ? (item as PaymentItem).invoice_number || (item as PaymentItem).payment_id
          : (item as BillItem).invoice_number || item.id;
        const filename = `EquityEdge_Tax_Invoice_${ref}.pdf`;

        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);

        this.showNotification(`✓ Downloaded authentic Indian GST receipt ${filename}`, 'success');
      },
      error: () => {
        this.actionLoading.set(false);
        this.showNotification('Could not download PDF receipt. Please try again.', 'error');
      },
    });
  }

  // Submit Company Operational Expense Request (Agent / Staff)
  submitCompanyBillRequest(): void {
    const purpose = this.reqPurpose().trim();
    if (!purpose) {
      this.showNotification('Please specify the purpose of payment.', 'error');
      return;
    }
    const amount = Number(this.reqAmount());
    if (!amount || amount <= 0) {
      this.showNotification('Please enter a valid expense amount.', 'error');
      return;
    }

    const payload = {
      company_name: this.reqCompanyName().trim() || 'EquityEdge Technologies Pvt. Ltd.',
      store_id: this.reqStoreId() || undefined,
      store_name: this.reqStoreName() || undefined,
      request_type: this.reqType(),
      payment_purpose: purpose,
      amount: amount,
      due_date: this.reqDueDate(),
      description: this.reqDescription().trim(),
      attachment: this.reqAttachment() || undefined,
      requested_by: this.reqRequestedBy().trim() || undefined,
    };

    this.actionLoading.set(true);
    this.billingApi.createBillRequest(payload).subscribe({
      next: (res) => {
        this.actionLoading.set(false);
        this.closeCreateCompanyBillModal();
        const ref = res?.invoice_number || res?.bill_number || 'REQ';
        this.showNotification(`✓ Company bill request ${ref} for "${this.reqType()}" submitted successfully! Status: Requested 🔵`, 'success');
        this.loadData();
      },
      error: (err) => {
        this.actionLoading.set(false);
        const msg = err?.error?.detail || 'Failed to submit company bill request.';
        this.showNotification(msg, 'error');
      },
    });
  }

  // Approve Company Bill (Super User or Super Admin)
  approveCompanyBill(bill: BillItem): void {
    if (this.isAgent) {
      this.showNotification('Operational Agents are not authorized to approve bill requests.', 'error');
      return;
    }

    this.actionLoading.set(true);
    this.billingApi.approveBill(bill.id).subscribe({
      next: () => {
        this.actionLoading.set(false);
        const ref = bill.invoice_number || bill.bill_number || bill.id;
        this.showNotification(`✓ Company bill request ${ref} approved successfully! Status: Approved 🟢`, 'success');
        this.loadData();
      },
      error: (err) => {
        this.actionLoading.set(false);
        const msg = err?.error?.detail || 'Failed to approve company bill request.';
        this.showNotification(msg, 'error');
      },
    });
  }

  // Reject Company Bill Modal Controls (Super User or Super Admin)
  openRejectCompanyBillModal(bill: BillItem): void {
    if (this.isAgent) {
      this.showNotification('Operational Agents cannot reject bill requests.', 'error');
      return;
    }
    this.selectedBillToReject.set(bill);
    this.billRejectionReason.set('Operational budget limit exceeded or supporting invoice proof unclear.');
    this.showRejectBillModal.set(true);
  }

  closeRejectCompanyBillModal(): void {
    this.showRejectBillModal.set(false);
    this.selectedBillToReject.set(null);
    this.billRejectionReason.set('');
  }

  confirmRejectCompanyBill(): void {
    const bill = this.selectedBillToReject();
    if (!bill) return;

    const reason = this.billRejectionReason().trim() || 'Request rejected per operational budget policy.';
    this.actionLoading.set(true);
    this.billingApi.rejectBill(bill.id, reason).subscribe({
      next: () => {
        this.actionLoading.set(false);
        this.closeRejectCompanyBillModal();
        const ref = bill.invoice_number || bill.bill_number || bill.id;
        this.showNotification(`✓ Bill request ${ref} rejected. Status: Rejected 🔴`, 'success');
        this.loadData();
      },
      error: (err) => {
        this.actionLoading.set(false);
        const msg = err?.error?.detail || 'Failed to reject bill request.';
        this.showNotification(msg, 'error');
      },
    });
  }

  // Mark as Paid Modal Controls (SUPER ADMIN EXCLUSIVE)
  openMarkPaidModal(bill: BillItem): void {
    if (!this.isSuperAdmin) {
      this.showNotification('Access Denied: Only Super Admin has exclusive authority to mark bills as Paid.', 'error');
      return;
    }
    this.selectedBillToMarkPaid.set(bill);
    this.paidPaymentMethod.set('Corporate Escrow / RTGS');
    this.paidTxnId.set(`UTR-RBI-${Math.floor(1000000000 + Math.random() * 9000000000)}`);
    this.paidNotes.set('Disbursed via Corporate Treasury Bank Account');
    this.showMarkPaidModal.set(true);
  }

  closeMarkPaidModal(): void {
    this.showMarkPaidModal.set(false);
    this.selectedBillToMarkPaid.set(null);
  }

  confirmMarkBillPaid(): void {
    if (!this.isSuperAdmin) {
      this.showNotification('Access Denied: Only Super Admin can mark bills as Paid.', 'error');
      return;
    }

    const bill = this.selectedBillToMarkPaid();
    if (!bill) return;

    const payload = {
      payment_method: this.paidPaymentMethod(),
      transaction_id: this.paidTxnId().trim() || undefined,
      notes: this.paidNotes().trim() || undefined,
    };

    this.actionLoading.set(true);
    this.billingApi.markBillPaid(bill.id, payload).subscribe({
      next: (res) => {
        this.actionLoading.set(false);
        this.closeMarkPaidModal();
        const ref = res?.invoice_number || bill.invoice_number || bill.id;
        this.showNotification(
          `✓ Company bill ${ref} officially marked as PAID by Super Admin! Receipt generated. Status: Paid ✅`,
          'success'
        );
        this.loadData();
      },
      error: (err) => {
        this.actionLoading.set(false);
        const msg = err?.error?.detail || 'Failed to mark company bill as paid.';
        this.showNotification(msg, 'error');
      },
    });
  }

  // Download Corporate Bill Receipt (PDF generated via ReportLab)
  downloadCompanyBillReceipt(bill: BillItem): void {
    this.actionLoading.set(true);
    this.billingApi.downloadBillReceiptPdf(bill.id).subscribe({
      next: (blob: Blob) => {
        this.actionLoading.set(false);
        const ref = bill.invoice_number || bill.bill_number || bill.id;
        const filename = `Corporate_Voucher_${ref}.pdf`;

        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);

        this.showNotification(`✓ Downloaded corporate voucher ${filename}`, 'success');
      },
      error: () => {
        this.actionLoading.set(false);
        this.showNotification('Could not download corporate PDF receipt.', 'error');
      },
    });
  }

  // UI Status Badges and Icons (5-Stage Status Lifecycle)
  statusIcon(status: string): string {
    const st = (status || '').toLowerCase();
    switch (st) {
      case 'requested':
        return '🔵';
      case 'pending':
        return '🟡';
      case 'approved':
        return '🟢';
      case 'paid':
        return '✅';
      case 'rejected':
        return '🔴';
      default:
        return '⚪';
    }
  }

  statusClass(status: string): string {
    const st = (status || '').toLowerCase();
    switch (st) {
      case 'paid':
      case 'completed':
        return 'pill success pill-paid';
      case 'approved':
        return 'pill primary pill-approved';
      case 'pending':
      case 'pending approval':
      case 'pending_approval':
        return 'pill warning pill-pending';
      case 'requested':
        return 'pill info pill-requested';
      case 'rejected':
      case 'failed':
        return 'pill danger pill-rejected';
      case 'refunded':
        return 'pill purple';
      case 'unpaid':
      default:
        return 'pill muted-pill';
    }
  }

  showNotification(msg: string, type: 'success' | 'error' = 'success'): void {
    this.notificationMsg.set(msg);
    this.notificationType.set(type);
    setTimeout(() => {
      if (this.notificationMsg() === msg) {
        this.notificationMsg.set('');
      }
    }, 6000);
  }
}
