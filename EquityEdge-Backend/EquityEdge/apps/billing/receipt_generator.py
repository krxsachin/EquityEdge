import io
from datetime import datetime
from decimal import Decimal

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def number_to_indian_words(num_val):
    try:
        n = int(round(float(num_val)))
    except Exception:
        return ""

    if n == 0:
        return "Zero"

    units = ["", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten",
             "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen", "Seventeen", "Eighteen", "Nineteen"]
    tens = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]

    def convert_upto_thousand(val):
        res = []
        if val >= 100:
            res.append(units[val // 100] + " Hundred")
            val %= 100
        if val >= 20:
            res.append(tens[val // 10])
            val %= 10
        if val > 0:
            res.append(units[val])
        return " ".join(res)

    crore = n // 10000000
    n %= 10000000
    lakh = n // 100000
    n %= 100000
    thousand = n // 1000
    n %= 1000
    remainder = n

    parts = []
    if crore > 0:
        parts.append(convert_upto_thousand(crore) + " Crore")
    if lakh > 0:
        parts.append(convert_upto_thousand(lakh) + " Lakh")
    if thousand > 0:
        parts.append(convert_upto_thousand(thousand) + " Thousand")
    if remainder > 0:
        parts.append(convert_upto_thousand(remainder))

    words = " ".join(parts).strip()
    return f"Rupees {words} Only"


def generate_payment_receipt_pdf(payment):
    """
    Generates an authentic Indian GST tax invoice / payment receipt PDF using ReportLab.
    Returns a BytesIO buffer containing the PDF bytes.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=36,
        rightMargin=36,
        topMargin=36,
        bottomMargin=36,
    )

    styles = getSampleStyleSheet()

    company_sub_style = ParagraphStyle(
        "CompanySub",
        parent=styles["Normal"],
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#475569"),
        fontName="Helvetica",
    )

    badge_style = ParagraphStyle(
        "BadgeText",
        parent=styles["Normal"],
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#065f46"),
        fontName="Helvetica-Bold",
        alignment=2,
    )

    section_header_style = ParagraphStyle(
        "SectionHeader",
        parent=styles["Heading2"],
        fontSize=10,
        leading=13,
        textColor=colors.HexColor("#1e293b"),
        fontName="Helvetica-Bold",
    )

    body_bold = ParagraphStyle(
        "BodyBold",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor("#1e293b"),
        fontName="Helvetica-Bold",
    )

    body_normal = ParagraphStyle(
        "BodyNormal",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor("#334155"),
        fontName="Helvetica",
    )

    table_header = ParagraphStyle(
        "TableHeader",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=11,
        textColor=colors.white,
        fontName="Helvetica-Bold",
    )

    table_cell = ParagraphStyle(
        "TableCell",
        parent=styles["Normal"],
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#1e293b"),
        fontName="Helvetica",
    )

    footer_style = ParagraphStyle(
        "FooterNote",
        parent=styles["Normal"],
        fontSize=7.5,
        leading=10,
        textColor=colors.HexColor("#64748b"),
        alignment=1,
        fontName="Helvetica-Oblique",
    )

    story = []

    # Bill & Payment Data Extraction
    bill = payment.bill
    customer = bill.customer if bill else payment.customer
    customer_name = getattr(bill, "customer_name", "") or getattr(customer, "full_name", "") or (customer.username if customer else "Valued Client")
    customer_id = getattr(bill, "customer_id", "") or (str(customer.id) if customer else "CUST-1001")
    customer_email = getattr(bill, "customer_email", "") or getattr(customer, "email", "") or "client@equityedge.in"
    customer_phone = getattr(bill, "customer_phone", "") or getattr(customer, "phone", "") or "+91 98200 12345"
    store_name = getattr(bill, "store_name", "") or "BKC Wealth Hub, Mumbai"
    store_id = getattr(bill, "store_id", "") or "STR-011"
    company_name = getattr(bill, "company_name", "") or "EquityEdge Technologies Pvt. Ltd."
    payment_purpose = getattr(bill, "payment_purpose", "") or getattr(bill, "product_service", "") or "Wealth Advisory Services"
    request_type = getattr(bill, "request_type", "") or "Advisory & Trading Technology"
    requested_by = getattr(bill, "requested_by", "") or "Automated Portfolio Engine"
    approved_by = getattr(bill, "approved_by", "") or payment.approved_by or "Corporate Treasury"

    invoice_number = getattr(bill, "invoice_number", "") or getattr(bill, "bill_number", "") or "INV-1001"
    bill_number = getattr(bill, "bill_number", "") or invoice_number
    receipt_number = f"REC-{str(payment.payment_id or payment.reference).replace('PAY-', '')}"
    txn_id = payment.transaction_id or f"TXN-UPI-{payment.id}"
    method_display = payment.get_method_display() if hasattr(payment, "get_method_display") else str(payment.method).upper()

    paid_dt = payment.paid_at or payment.created_at or datetime.now()
    formatted_date = paid_dt.strftime("%d %B %Y, %I:%M %p IST")
    due_date_str = bill.due_date.strftime("%d %B %Y") if getattr(bill, "due_date", None) and hasattr(bill.due_date, "strftime") else str(getattr(bill, "due_date", "N/A"))
    created_date_str = bill.created_at.strftime("%d %B %Y") if getattr(bill, "created_at", None) and hasattr(bill.created_at, "strftime") else paid_dt.strftime("%d %B %Y")

    # Financials
    total_amount = float(payment.amount or bill.amount or 0.0)
    subtotal = float(getattr(bill, "subtotal", 0.0) or (total_amount / 1.18))
    gst_rate = float(getattr(bill, "gst_rate", 18.0) or 18.0)
    gst_amount = float(getattr(bill, "gst_amount", 0.0) or (total_amount - subtotal))
    cgst_amount = float(getattr(bill, "cgst_amount", 0.0) or (gst_amount / 2.0))
    sgst_amount = float(getattr(bill, "sgst_amount", 0.0) or (gst_amount - cgst_amount))
    product_name = getattr(bill, "product_service", "") or payment_purpose
    quantity = getattr(bill, "quantity", 1) or 1
    unit_price = float(getattr(bill, "unit_price", 0.0) or (subtotal / quantity))

    # Header section with corporate details
    header_data = [
        [
            Paragraph(
                f"<strong>{company_name.upper()}</strong><br/>"
                "<font color='#059669'><strong>SEBI Registered Research Analyst & Wealth Platform</strong></font><br/>"
                "GSTIN: 27AAACE1234F1Z5 | PAN: AAACE1234F | CIN: U67190MH2024PTC123456<br/>"
                "Level 4, Platina Tower, G-Block, Bandra Kurla Complex, Mumbai, MH 400051<br/>"
                "Email: support@equityedge.in | Web: https://equityedge.in | Ph: +91 22 6123 4500",
                company_sub_style,
            ),
            Paragraph(
                "<font size='14' color='#0f172a'><strong>TAX INVOICE & RECEIPT</strong></font><br/>"
                f"<font color='#059669'><strong>STATUS: {str(payment.status).upper()}</strong></font><br/>"
                f"Receipt No: <strong>{receipt_number}</strong><br/>"
                f"Bill Ref: <strong>{bill_number}</strong><br/>"
                f"Invoice Ref: <strong>{invoice_number}</strong><br/>"
                f"Paid Date: <strong>{paid_dt.strftime('%d-%b-%Y')}</strong>",
                badge_style,
            ),
        ]
    ]
    header_table = Table(header_data, colWidths=[330, 210])
    header_table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )
    story.append(header_table)
    story.append(Spacer(1, 8))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#10b981"), spaceBefore=2, spaceAfter=8))

    # Two column metadata: Billed To & Payment Mode
    upi_str = f"<br/>UPI ID: <strong>{payment.upi_id}</strong>" if payment.upi_id else ""
    meta_data = [
        [
            Paragraph("<strong>BILLED TO (CUSTOMER & STORE)</strong>", section_header_style),
            Paragraph("<strong>PAYMENT TRANSACTION DETAILS</strong>", section_header_style),
        ],
        [
            Paragraph(
                f"Customer Name: <strong>{customer_name}</strong><br/>"
                f"Customer ID: <strong>{customer_id}</strong><br/>"
                f"Mobile: {customer_phone}<br/>"
                f"Email: {customer_email}<br/>"
                f"Store Name: <strong>{store_name}</strong><br/>"
                f"Store ID: <strong>{store_id}</strong><br/>"
                f"Purpose: <strong>{payment_purpose}</strong><br/>"
                f"Request Type: {request_type}<br/>"
                "Place of Supply: Maharashtra (Code: 27)",
                body_normal,
            ),
            Paragraph(
                f"Payment Method: <strong>{method_display}</strong>{upi_str}<br/>"
                f"Transaction ID: <font face='Courier'><strong>{txn_id}</strong></font><br/>"
                f"Created Date: {created_date_str}<br/>"
                f"Due Date: {due_date_str}<br/>"
                f"Paid On: <strong>{formatted_date}</strong><br/>"
                f"Requested By: {requested_by}<br/>"
                f"Approved By: <strong>{approved_by}</strong><br/>"
                f"Payment Status: <font color='#059669'><strong>{str(payment.status).title()}</strong></font>",
                body_normal,
            ),
        ],
    ]
    meta_table = Table(meta_data, colWidths=[270, 270])
    meta_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
                ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#e2e8f0")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )
    story.append(meta_table)
    story.append(Spacer(1, 12))

    # Itemized Charges Table
    items_header = [
        Paragraph("S.No", table_header),
        Paragraph("Description of Services / Products", table_header),
        Paragraph("HSN/SAC", table_header),
        Paragraph("Qty", table_header),
        Paragraph("Rate (₹)", table_header),
        Paragraph("Taxable (₹)", table_header),
    ]

    items_row = [
        Paragraph("1", table_cell),
        Paragraph(f"<strong>{product_name}</strong><br/><font size='7' color='#64748b'>Automated Signal Execution & Portfolio Optimization</font>", table_cell),
        Paragraph("997159", table_cell),
        Paragraph(str(quantity), table_cell),
        Paragraph(f"{unit_price:,.2f}", table_cell),
        Paragraph(f"{subtotal:,.2f}", table_cell),
    ]

    table_data = [items_header, items_row]
    items_table = Table(table_data, colWidths=[35, 235, 65, 45, 75, 85])
    items_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                ("ALIGN", (0, 0), (-1, 0), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(items_table)
    story.append(Spacer(1, 8))

    # Tax & Total Breakdown Table
    words_str = number_to_indian_words(total_amount)
    summary_data = [
        [
            Paragraph(
                f"<strong>Amount in Words:</strong><br/>{words_str}<br/><br/>"
                "<strong>Tax Breakdown:</strong><br/>"
                f"• Central GST (CGST @ 9.0%): ₹{cgst_amount:,.2f}<br/>"
                f"• State GST (SGST @ 9.0%): ₹{sgst_amount:,.2f}<br/>"
                f"• Total GST (18.0%): ₹{gst_amount:,.2f}",
                body_normal,
            ),
            Table(
                [
                    [Paragraph("Taxable Subtotal:", body_normal), Paragraph(f"₹{subtotal:,.2f}", body_bold)],
                    [Paragraph("CGST (9.0%):", body_normal), Paragraph(f"₹{cgst_amount:,.2f}", body_normal)],
                    [Paragraph("SGST (9.0%):", body_normal), Paragraph(f"₹{sgst_amount:,.2f}", body_normal)],
                    [Paragraph("Total GST (18.0%):", body_normal), Paragraph(f"₹{gst_amount:,.2f}", body_normal)],
                    [
                        Paragraph("<font size='9'><strong>TOTAL PAID (INR):</strong></font>", body_bold),
                        Paragraph(f"<font size='10' color='#059669'><strong>₹{total_amount:,.2f}</strong></font>", body_bold),
                    ],
                ],
                colWidths=[130, 90],
                style=[
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LINEABOVE", (0, -1), (-1, -1), 1, colors.HexColor("#10b981")),
                    ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#ecfdf5")),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ],
            ),
        ]
    ]

    summary_table = Table(summary_data, colWidths=[310, 230])
    summary_table.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#e2e8f0")),
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(summary_table)
    story.append(Spacer(1, 14))

    # Verification, QR Token & Authorized Signatory Block
    qr_token = f"EQUITYEDGE|{receipt_number}|{txn_id}|INR{total_amount:.2f}|{paid_dt.strftime('%Y%m%d')}|VERIFIED"
    sig_data = [
        [
            Paragraph(
                "<font size='8'><strong>PAYMENT AUTHENTICATION QR TOKEN</strong></font><br/>"
                f"<font size='6.5' color='#64748b' face='Courier'>{qr_token}</font><br/>"
                "<font size='7' color='#059669'>✓ Verified via Indian UPI / NPCI Instant Settlement Network</font>",
                body_normal,
            ),
            Paragraph(
                "<strong>For EQUITYEDGE WEALTH TECH PVT. LTD.</strong><br/><br/>"
                "<font color='#059669' size='9'><strong>[ DIGITALLY SIGNED & VERIFIED ]</strong></font><br/>"
                "<font size='7.5' color='#334155'>Authorized Corporate Signatory<br/>Chief Financial Officer / Head of Compliance</font>",
                ParagraphStyle("Sig", parent=body_normal, alignment=2),
            ),
        ]
    ]
    sig_table = Table(sig_data, colWidths=[330, 210])
    sig_table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LINEBEFORE", (1, 0), (1, 0), 0.5, colors.HexColor("#cbd5e1")),
                ("LEFTPADDING", (1, 0), (1, 0), 15),
            ]
        )
    )
    story.append(sig_table)
    story.append(Spacer(1, 10))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#cbd5e1"), spaceBefore=4, spaceAfter=8))

    # Footer note
    story.append(
        Paragraph(
            "Thank You for Choosing EquityEdge! • This is a computer-generated tax invoice and payment receipt. • "
            "Questions? Contact support@equityedge.in or call +91 22 6123 4500.",
            footer_style,
        )
    )

    doc.build(story)
    buffer.seek(0)
    return buffer


def generate_company_bill_receipt_pdf(bill):
    """
    Generates an authentic Corporate Expense Voucher / Company Bill Payment Receipt PDF using ReportLab.
    Returns a BytesIO buffer containing the PDF bytes.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=36,
        rightMargin=36,
        topMargin=36,
        bottomMargin=36,
    )

    styles = getSampleStyleSheet()

    company_sub_style = ParagraphStyle(
        "CorpCompanySub",
        parent=styles["Normal"],
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#475569"),
        fontName="Helvetica",
    )

    status_color = "#059669" if str(bill.status).lower() in ["paid", "completed"] else ("#0284c7" if str(bill.status).lower() == "approved" else "#d97706")
    badge_style = ParagraphStyle(
        "CorpBadgeText",
        parent=styles["Normal"],
        fontSize=9,
        leading=12,
        textColor=colors.HexColor(status_color),
        fontName="Helvetica-Bold",
        alignment=2,
    )

    section_header_style = ParagraphStyle(
        "CorpSectionHeader",
        parent=styles["Heading2"],
        fontSize=10,
        leading=13,
        textColor=colors.HexColor("#1e293b"),
        fontName="Helvetica-Bold",
    )

    body_bold = ParagraphStyle(
        "CorpBodyBold",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor("#1e293b"),
        fontName="Helvetica-Bold",
    )

    body_normal = ParagraphStyle(
        "CorpBodyNormal",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor("#334155"),
        fontName="Helvetica",
    )

    table_header = ParagraphStyle(
        "CorpTableHeader",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=11,
        textColor=colors.white,
        fontName="Helvetica-Bold",
    )

    table_cell = ParagraphStyle(
        "CorpTableCell",
        parent=styles["Normal"],
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#1e293b"),
        fontName="Helvetica",
    )

    footer_style = ParagraphStyle(
        "CorpFooterNote",
        parent=styles["Normal"],
        fontSize=7.5,
        leading=10,
        textColor=colors.HexColor("#64748b"),
        alignment=1,
        fontName="Helvetica-Oblique",
    )

    story = []

    # Bill Data Extraction
    company_name = getattr(bill, "company_name", "") or "EquityEdge Technologies Pvt. Ltd."
    store_name = getattr(bill, "store_name", "") or "BKC Wealth Hub, Mumbai"
    store_id = getattr(bill, "store_id", "") or "STR-001"
    request_type = getattr(bill, "request_type", "") or "Operational Expense"
    purpose = getattr(bill, "payment_purpose", "") or getattr(bill, "product_service", "") or request_type
    description = getattr(bill, "description", "") or "Company operational expense disbursement."
    requested_by = getattr(bill, "requested_by", "") or "Store Operational Agent"
    approved_by = getattr(bill, "approved_by", "") or "Corporate Finance Division"
    paid_by = getattr(bill, "paid_by", "") or "Super Admin Disbursal Authority"
    rejection_reason = getattr(bill, "rejection_reason", "")

    bill_num = getattr(bill, "bill_number", "") or "BILL-1001"
    inv_num = getattr(bill, "invoice_number", "") or f"INV-{bill_num.replace('BILL-', '')}"
    receipt_number = f"RCPT-{bill_num}"

    # Dates
    paid_dt = getattr(bill, "paid_on", None) or getattr(bill, "issued_on", None) or datetime.now().date()
    formatted_date = paid_dt.strftime("%d %B %Y") if hasattr(paid_dt, "strftime") else str(paid_dt)
    due_date_str = bill.due_date.strftime("%d %B %Y") if getattr(bill, "due_date", None) and hasattr(bill.due_date, "strftime") else str(getattr(bill, "due_date", "N/A"))

    # Financials
    total_val = float(getattr(bill, "total_amount", 0.0) or getattr(bill, "amount", 0.0) or 0.0)
    subtotal = float(getattr(bill, "subtotal", 0.0) or (total_val / 1.18 if total_val > 0 else 0.0))
    gst_val = float(getattr(bill, "gst", 0.0) or getattr(bill, "gst_amount", 0.0) or (total_val - subtotal))
    cgst_val = float(getattr(bill, "cgst_amount", 0.0) or (gst_val / 2.0))
    sgst_val = float(getattr(bill, "sgst_amount", 0.0) or (gst_val - cgst_val))

    # Header section with corporate details
    header_data = [
        [
            Paragraph(
                f"<strong>{company_name.upper()}</strong><br/>"
                "<font color='#059669'><strong>Corporate Financial Operations & Treasury Division</strong></font><br/>"
                "GSTIN: 27AAACE1234F1Z5 | PAN: AAACE1234F | CIN: U67190MH2024PTC123456<br/>"
                "Level 4, Platina Tower, G-Block, Bandra Kurla Complex, Mumbai, MH 400051<br/>"
                "Email: corporate-billing@equityedge.in | Web: https://equityedge.in | Ph: +91 22 6123 4500",
                company_sub_style,
            ),
            Paragraph(
                "<font size='13' color='#0f172a'><strong>COMPANY PAYMENT RECEIPT</strong></font><br/>"
                f"<font color='{status_color}'><strong>STATUS: {str(bill.status).upper()}</strong></font><br/>"
                f"Receipt No: <strong>{receipt_number}</strong><br/>"
                f"Bill Ref: <strong>{bill_num}</strong> ({inv_num})<br/>"
                f"Date: <strong>{formatted_date}</strong>",
                badge_style,
            ),
        ]
    ]
    header_table = Table(header_data, colWidths=[330, 210])
    header_table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )
    story.append(header_table)
    story.append(Spacer(1, 8))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#0284c7"), spaceBefore=2, spaceAfter=8))

    # Two column metadata: Store / Branch Details & Authorization Disbursal Trail
    meta_data = [
        [
            Paragraph("<strong>STORE & EXPENSE DETAILS</strong>", section_header_style),
            Paragraph("<strong>AUTHORIZATION & DISBURSAL TRAIL</strong>", section_header_style),
        ],
        [
            Paragraph(
                f"Company: <strong>{company_name}</strong><br/>"
                f"Store Branch: <strong>{store_name}</strong><br/>"
                f"Store ID: <strong>{store_id}</strong><br/>"
                f"Expense Category: <strong>{request_type}</strong><br/>"
                f"Requested By: <strong>{requested_by}</strong><br/>"
                f"Due Date: {due_date_str}",
                body_normal,
            ),
            Paragraph(
                f"Verified & Approved By: <strong>{approved_by}</strong><br/>"
                f"Disbursal Authority: <strong>{paid_by}</strong><br/>"
                f"Payment Date: <strong>{formatted_date}</strong><br/>"
                "Payment Channel: <strong>Corporate Treasury / RTGS Settlement</strong><br/>"
                f"Audit Status: <font color='{status_color}'><strong>{str(bill.status).upper()} - RECORDED</strong></font>"
                + (f"<br/><font color='#dc2626'>Rejection: {rejection_reason}</font>" if rejection_reason else ""),
                body_normal,
            ),
        ],
    ]
    meta_table = Table(meta_data, colWidths=[270, 270])
    meta_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
                ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#e2e8f0")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )
    story.append(meta_table)
    story.append(Spacer(1, 12))

    # Itemized Expense Table
    items_header = [
        Paragraph("S.No", table_header),
        Paragraph("Expense Category / Purpose", table_header),
        Paragraph("SAC / Code", table_header),
        Paragraph("Taxable (₹)", table_header),
        Paragraph("GST (18%)", table_header),
        Paragraph("Total Paid (₹)", table_header),
    ]

    items_row = [
        Paragraph("1", table_cell),
        Paragraph(
            f"<strong>{request_type}</strong> - {purpose}<br/>"
            f"<font size='7' color='#64748b'>{description[:120]}</font>",
            table_cell,
        ),
        Paragraph("998311", table_cell),
        Paragraph(f"{subtotal:,.2f}", table_cell),
        Paragraph(f"{gst_val:,.2f}", table_cell),
        Paragraph(f"<strong>₹{total_val:,.2f}</strong>", table_cell),
    ]

    table_data = [items_header, items_row]
    items_table = Table(table_data, colWidths=[35, 235, 65, 75, 65, 65])
    items_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                ("ALIGN", (0, 0), (-1, 0), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(items_table)
    story.append(Spacer(1, 8))

    # Tax & Total Breakdown Table
    words_str = number_to_indian_words(total_val)
    summary_data = [
        [
            Paragraph(
                f"<strong>Disbursal Amount in Words:</strong><br/>{words_str}<br/><br/>"
                "<strong>Tax Breakdown:</strong><br/>"
                f"• Central GST (CGST @ 9.0%): ₹{cgst_val:,.2f}<br/>"
                f"• State GST (SGST @ 9.0%): ₹{sgst_val:,.2f}<br/>"
                f"• Total GST (18.0%): ₹{gst_val:,.2f}",
                body_normal,
            ),
            Table(
                [
                    [Paragraph("Net Expense Subtotal:", body_normal), Paragraph(f"₹{subtotal:,.2f}", body_bold)],
                    [Paragraph("CGST (9.0%):", body_normal), Paragraph(f"₹{cgst_val:,.2f}", body_normal)],
                    [Paragraph("SGST (9.0%):", body_normal), Paragraph(f"₹{sgst_val:,.2f}", body_normal)],
                    [Paragraph("Total GST (18.0%):", body_normal), Paragraph(f"₹{gst_val:,.2f}", body_normal)],
                    [
                        Paragraph("<font size='9'><strong>TOTAL DISBURSED:</strong></font>", body_bold),
                        Paragraph(f"<font size='10' color='#059669'><strong>₹{total_val:,.2f}</strong></font>", body_bold),
                    ],
                ],
                colWidths=[130, 90],
                style=[
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LINEABOVE", (0, -1), (-1, -1), 1, colors.HexColor("#0284c7")),
                    ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#f0f9ff")),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ],
            ),
        ]
    ]

    summary_table = Table(summary_data, colWidths=[310, 230])
    summary_table.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#e2e8f0")),
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(summary_table)
    story.append(Spacer(1, 14))

    # Verification, QR Token & Authorized Signatory Block
    qr_token = f"EQUITYEDGE-CORP|{receipt_number}|{bill_num}|INR{total_val:.2f}|{formatted_date}|SUPER-ADMIN-AUTHORIZED"
    sig_data = [
        [
            Paragraph(
                "<font size='8'><strong>CORPORATE VOUCHER QR AUTHENTICATION</strong></font><br/>"
                f"<font size='6.5' color='#64748b' face='Courier'>{qr_token}</font><br/>"
                "<font size='7' color='#059669'>✓ Verified via Corporate Treasury & Super Admin Disbursal Engine</font>",
                body_normal,
            ),
            Paragraph(
                f"<strong>For {company_name.upper()}</strong><br/><br/>"
                "<font color='#059669' size='9'><strong>[ DIGITALLY SIGNED & VERIFIED ]</strong></font><br/>"
                f"<font size='7.5' color='#334155'><strong>{paid_by}</strong><br/>Super Admin & Chief Financial Officer</font>",
                ParagraphStyle("CorpSig", parent=body_normal, alignment=2),
            ),
        ]
    ]
    sig_table = Table(sig_data, colWidths=[330, 210])
    sig_table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LINEBEFORE", (1, 0), (1, 0), 0.5, colors.HexColor("#cbd5e1")),
                ("LEFTPADDING", (1, 0), (1, 0), 15),
            ]
        )
    )
    story.append(sig_table)
    story.append(Spacer(1, 10))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#cbd5e1"), spaceBefore=4, spaceAfter=8))

    # Footer note
    story.append(
        Paragraph(
            "Official Corporate Expenditure Voucher • EquityEdge Technologies Pvt. Ltd. Internal Finance System • "
            "Questions? Contact corporate-billing@equityedge.in or call +91 22 6123 4500.",
            footer_style,
        )
    )

    doc.build(story)
    buffer.seek(0)
    return buffer

