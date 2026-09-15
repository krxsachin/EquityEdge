import { Injectable, inject } from '@angular/core';
import { Observable, map } from 'rxjs';

import { ApiClient } from './api-client';
import { BillItem, OrderItem, PaymentAnalytics, PaymentItem } from './models';

@Injectable({ providedIn: 'root' })
export class BillingApi {
  private readonly client = inject(ApiClient);

  getBills(params?: { status?: string; search?: string; store?: string; company?: string; purpose?: string; date?: string }): Observable<BillItem[]> {
    return this.client.get<any[]>('/billing/bills/', params).pipe(
      map((response) => {
        const list = Array.isArray(response) ? response : (response as any)?.results || [];
        return list.map((item: any) => this.normalizeBill(item));
      })
    );
  }

  getMyBills(): Observable<BillItem[]> {
    return this.client.get<any[]>('/billing/bills/mine/').pipe(
      map((response) => {
        const list = Array.isArray(response) ? response : (response as any)?.results || [];
        return list.map((item: any) => this.normalizeBill(item));
      })
    );
  }

  getPayments(params?: { status?: string; search?: string }): Observable<PaymentItem[]> {
    return this.client.get<any[]>('/payments/', params).pipe(
      map((response) => {
        const list = Array.isArray(response) ? response : (response as any)?.results || [];
        return list.map((item: any) => this.normalizePayment(item));
      })
    );
  }

  getPaymentAnalytics(): Observable<PaymentAnalytics> {
    return this.client.get<PaymentAnalytics>('/payments/analytics/');
  }

  payBill(billNumber: string, method: string = 'UPI', details?: any): Observable<any> {
    return this.client.post(`/billing/bills/${encodeURIComponent(billNumber)}/pay/`, {
      method,
      ...details,
    });
  }

  submitPayment(data: {
    bill_id?: string;
    invoice_number?: string;
    amount?: number;
    payment_method: string;
    upi_id?: string;
    bank_name?: string;
    transaction_id?: string;
  }): Observable<any> {
    return this.client.post('/payments/pay/', data);
  }

  approveBillPayment(billNumber: string): Observable<any> {
    return this.client.post(`/billing/bills/${encodeURIComponent(billNumber)}/approve/`, {});
  }

  approveBill(billId: string): Observable<any> {
    return this.client.post(`/billing/bills/${encodeURIComponent(billId)}/approve/`, {});
  }

  rejectBill(billId: string, reason: string): Observable<any> {
    return this.client.post(`/billing/bills/${encodeURIComponent(billId)}/reject/`, { reason });
  }

  markBillPaid(billId: string, data?: { payment_method?: string; transaction_id?: string; notes?: string }): Observable<any> {
    return this.client.post(`/billing/bills/${encodeURIComponent(billId)}/mark-paid/`, data || {});
  }

  downloadBillReceiptPdf(billId: string): Observable<Blob> {
    return this.client.downloadBlob(`/billing/bills/${encodeURIComponent(billId)}/receipt/`);
  }

  createBillRequest(data: any): Observable<any> {
    return this.client.post('/billing/bills/request/', data);
  }

  approvePayment(paymentId: string): Observable<any> {
    return this.client.post(`/payments/${encodeURIComponent(paymentId)}/approve/`, {});
  }

  rejectPayment(paymentId: string, reason: string): Observable<any> {
    return this.client.post(`/payments/${encodeURIComponent(paymentId)}/reject/`, { reason });
  }

  refundPayment(paymentId: string, reason: string): Observable<any> {
    return this.client.post(`/payments/${encodeURIComponent(paymentId)}/refund/`, { reason });
  }

  downloadPaymentReceipt(paymentId: string): Observable<Blob> {
    return this.client.downloadBlob(`/payments/${encodeURIComponent(paymentId)}/receipt/`);
  }

  downloadBill(billNumber: string): Observable<Blob> {
    return this.client.downloadBlob(`/billing/bills/${encodeURIComponent(billNumber)}/download/`);
  }

  createBill(data: any): Observable<any> {
    return this.client.post('/billing/bills/', data);
  }

  getOrders(): Observable<OrderItem[]> {
    return this.client.get<any[]>('/billing/orders/').pipe(
      map((response) => {
        const list = Array.isArray(response) ? response : (response as any)?.results || [];
        return list.map((item: any) => ({
          id: item.order_number || item.id,
          order_number: item.order_number || item.id,
          customer: item.customer || 'Customer User',
          product: item.product || 'Financial Product',
          quantity: Number(item.quantity) || 1,
          total: item.total || `₹0.00`,
          status: item.status || 'Pending',
          date: item.date || item.order_date || '',
        }));
      })
    );
  }

  createOrder(data: { product: string; quantity: number }): Observable<any> {
    return this.client.post('/billing/orders/', data);
  }

  updateOrderStatus(orderNumber: string, status: string): Observable<any> {
    return this.client.patch(`/billing/orders/${encodeURIComponent(orderNumber)}/status/`, { status });
  }

  private normalizeBill(item: any): BillItem {
    const rawTotal = item.total_amount || item.amount || 0;
    const totalDisplay = item.total_amount_display || (typeof rawTotal === 'number' ? `₹${rawTotal.toLocaleString('en-IN', { minimumFractionDigits: 2 })}` : String(rawTotal));
    const gstVal = item.gst || item.gst_amount || 0;
    const gstDisplay = typeof gstVal === 'number' ? `₹${gstVal.toLocaleString('en-IN', { minimumFractionDigits: 2 })}` : String(gstVal);
    return {
      id: item.id || item.invoice_number || item.bill_number,
      bill_number: item.bill_number || item.invoice_number || item.id,
      invoice_number: item.invoice_number || item.bill_number || item.id,
      company_name: item.company_name || 'EquityEdge Technologies Pvt. Ltd.',
      customer: item.customer_name || item.customer || item.requested_by || 'Valued Client',
      customer_name: item.customer_name || item.customer || item.requested_by || 'Valued Client',
      customer_email: item.customer_email || '',
      customer_phone: item.customer_phone || '',
      customer_id: item.customer_id ? String(item.customer_id) : '',
      store_id: item.store_id || 'STR-001',
      store_name: item.store_name || 'BKC Wealth Hub, Mumbai',
      request_type: item.request_type || 'Store Rent',
      payment_purpose: item.payment_purpose || item.product_service || item.notes || 'Operational Expense',
      product_service: item.payment_purpose || item.product_service || item.notes || 'Financial Advisory',
      quantity: Number(item.quantity) || 1,
      unit_price: item.unit_price || rawTotal,
      subtotal: item.subtotal || rawTotal,
      subtotal_display: item.subtotal_display || (typeof item.subtotal === 'number' ? `₹${item.subtotal.toLocaleString('en-IN', { minimumFractionDigits: 2 })}` : totalDisplay),
      gst_rate: Number(item.gst_rate) || 18,
      gst: gstVal,
      gst_display: gstDisplay,
      gst_amount: item.gst_amount || gstVal,
      gst_amount_display: item.gst_amount_display || gstDisplay,
      cgst_amount: item.cgst_amount || 0,
      cgst_amount_display: item.cgst_amount_display || '₹0.00',
      sgst_amount: item.sgst_amount || 0,
      sgst_amount_display: item.sgst_amount_display || '₹0.00',
      total_amount: rawTotal,
      total_amount_display: totalDisplay,
      amount: totalDisplay,
      description: item.description || '',
      attachment: item.attachment || '',
      requested_by: item.requested_by || '',
      approved_by: item.approved_by || '',
      paid_by: item.paid_by || '',
      paid_on: item.paid_on || '',
      rejection_reason: item.rejection_reason || '',
      status: (item.status || 'requested').toLowerCase(),
      status_display: item.status_display || item.status || 'Requested',
      due_date: item.due_date || '',
      notes: item.notes || item.description || '',
      date: item.paid_on || item.issued_on || item.date || item.created_at || '',
      created_at: item.created_at || '',
      receipt_url: item.receipt_url || '',
      payment_id: item.payment_id || '',
    };
  }

  private normalizePayment(item: any): PaymentItem {
    const rawAmount = item.amount || 0;
    const amountDisplay = item.amount_display || (typeof rawAmount === 'number' ? `₹${rawAmount.toLocaleString('en-IN', { minimumFractionDigits: 2 })}` : String(rawAmount));
    return {
      id: String(item.id),
      payment_id: item.payment_id || `PAY-${item.id}`,
      bill_id: item.bill_id ? String(item.bill_id) : '',
      invoice_number: item.invoice_number || '',
      customer_id: item.customer_id ? String(item.customer_id) : '',
      customer_name: item.customer_name || 'Valued Client',
      customer_email: item.customer_email || '',
      customer_phone: item.customer_phone || '',
      amount: rawAmount,
      amount_display: amountDisplay,
      payment_method: (item.payment_method || 'upi').toLowerCase(),
      payment_method_display: item.payment_method_display || item.payment_method?.toUpperCase() || 'UPI',
      upi_id: item.upi_id || '',
      bank_name: item.bank_name || '',
      transaction_id: item.transaction_id || '',
      status: (item.status || 'pending').toLowerCase(),
      status_display: item.status_display || item.status || 'Pending',
      approved_by: item.approved_by || '',
      approved_at: item.approved_at || '',
      rejection_reason: item.rejection_reason || '',
      refund_reason: item.refund_reason || '',
      receipt_url: item.receipt_url || '',
      paid_at: item.paid_at || '',
      created_at: item.created_at || '',
    };
  }
}

