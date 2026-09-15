from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.billing.models import Bill, Order, Payment
from apps.inventory.models import Stock, StockMovement
from apps.market.models import Holding, MarketStock, Portfolio
from apps.products.models import Product
from apps.store.models import CustomerProfile, Store


class Command(BaseCommand):
    help = "Seed demo data aligned to the frontend screens, use case diagram, and README."

    def handle(self, *args, **options):
        user_model = get_user_model()

        managed_emails = {
            "superadmin@stockwise.com",
            "superuser@stockwise.com",
            "agent@stockwise.com",
            "customer@stockwise.com",
            "emily@stockwise.com",
            "jane@stockwise.com",
            "admin@example.com",
            "superuser@example.com",
            "agent@example.com",
            "customer@example.com",
            "customer2@example.com",
        }
        managed_product_names = {
            "Gold ETF",
            "S&P 500 Index",
            "Treasury Bond",
            "Crypto Fund",
            "Wireless Mouse",
            "Laptop Stand",
            "Laser Printer",
            "LED Monitor",
        }
        managed_store_names = {
            "Downtown Branch",
            "Westside Office",
            "East Hub",
            "Main Warehouse",
            "City Outlet",
        }
        managed_order_numbers = {"ORD-001", "ORD-002", "ORD-003", "ORD-004", "ORD-0001", "ORD-0002"}
        managed_bill_numbers = {"BILL-001", "BILL-002", "BILL-003", "BILL-004", "BILL-0001", "BILL-0002"}
        managed_market_symbols = {"AAPL", "GOOGL", "MSFT", "TSLA", "AMZN", "NVDA", "META", "JPM"}
        managed_user_ids = list(user_model.objects.filter(email__in=managed_emails).values_list("pk", flat=True))
        managed_product_ids = list(Product.objects.filter(name__in=managed_product_names).values_list("pk", flat=True))
        managed_stock_ids = list(Stock.objects.filter(product_id__in=managed_product_ids).values_list("pk", flat=True))
        managed_market_ids = list(MarketStock.objects.filter(symbol__in=managed_market_symbols).values_list("pk", flat=True))

        Payment.objects.filter(reference__in={"PAY-00001", "PAY-00002", "PAY-00003"}).delete()
        Bill.objects.filter(bill_number__in=managed_bill_numbers).delete()
        Order.objects.filter(order_number__in=managed_order_numbers).delete()
        Holding.objects.filter(stock_id__in=managed_market_ids).delete()
        Portfolio.objects.filter(customer_id__in=managed_user_ids).delete()
        StockMovement.objects.filter(stock_id__in=managed_stock_ids).delete()
        Product.objects.filter(name__in=managed_product_names).delete()
        MarketStock.objects.filter(symbol__in=managed_market_symbols).delete()
        CustomerProfile.objects.filter(user_id__in=managed_user_ids).delete()
        Store.objects.filter(name__in=managed_store_names).delete()
        user_model.objects.filter(email__in=managed_emails).delete()

        user_specs = [
            {
                "email": "superadmin@stockwise.com",
                "password": "superadmin123",
                "full_name": "John Smith",
                "phone": "9000000001",
                "role": user_model.Role.SUPER_ADMIN,
                "status": user_model.Status.ACTIVE,
            },
            {
                "email": "superuser@stockwise.com",
                "password": "superuser123",
                "full_name": "Sarah Connor",
                "phone": "9000000002",
                "role": user_model.Role.SUPER_USER,
                "status": user_model.Status.ACTIVE,
            },
            {
                "email": "agent@stockwise.com",
                "password": "agent123",
                "full_name": "Robert Wilson",
                "phone": "9000000003",
                "role": user_model.Role.AGENT,
                "status": user_model.Status.ACTIVE,
            },
            {
                "email": "customer@stockwise.com",
                "password": "customer123",
                "full_name": "Mike Johnson",
                "phone": "9000000004",
                "role": user_model.Role.CUSTOMER,
                "status": user_model.Status.ACTIVE,
            },
            {
                "email": "emily@stockwise.com",
                "password": "customer123",
                "full_name": "Emily Davis",
                "phone": "9000000005",
                "role": user_model.Role.CUSTOMER,
                "status": user_model.Status.INACTIVE,
            },
            {
                "email": "jane@stockwise.com",
                "password": "customer123",
                "full_name": "Jane Doe",
                "phone": "9000000006",
                "role": user_model.Role.CUSTOMER,
                "status": user_model.Status.ACTIVE,
            },
        ]

        users = {}
        for spec in user_specs:
            payload = spec.copy()
            password = payload.pop("password")
            user = user_model.objects.create_user(password=password, **payload)
            users[user.email] = user

        stores = {}
        store_specs = [
            {
                "name": "Downtown Branch",
                "location": "123 Main St, NY",
                "manager": users["superadmin@stockwise.com"],
                "status": Store.Status.ACTIVE,
            },
            {
                "name": "Westside Office",
                "location": "456 West Ave, LA",
                "manager": users["superuser@stockwise.com"],
                "status": Store.Status.ACTIVE,
            },
            {
                "name": "East Hub",
                "location": "789 East Blvd, Chicago",
                "manager": users["superuser@stockwise.com"],
                "status": Store.Status.MAINTENANCE,
            },
        ]
        for spec in store_specs:
            store = Store.objects.create(**spec)
            stores[store.name] = store

        customer_specs = [
            {
                "user": users["customer@stockwise.com"],
                "store": stores["Downtown Branch"],
                "address": "21 Park Avenue, New York",
                "loyalty_points": 120,
            },
            {
                "user": users["emily@stockwise.com"],
                "store": stores["East Hub"],
                "address": "88 Lake Shore Dr, Chicago",
                "loyalty_points": 45,
            },
            {
                "user": users["jane@stockwise.com"],
                "store": stores["Westside Office"],
                "address": "14 Sunset Blvd, Los Angeles",
                "loyalty_points": 90,
            },
        ]
        for spec in customer_specs:
            CustomerProfile.objects.create(**spec)

        products = {}
        product_specs = [
            {
                "name": "Gold ETF",
                "category": "Commodities",
                "description": "Exchange traded fund tracking gold performance.",
                "unit_price": Decimal("182.50"),
                "quality_status": Product.QualityStatus.APPROVED,
                "quantity": 500,
                "reorder_level": 100,
                "location": "A-01",
            },
            {
                "name": "S&P 500 Index",
                "category": "Index Fund",
                "description": "Broad market index product aligned with large-cap equities.",
                "unit_price": Decimal("445.20"),
                "quality_status": Product.QualityStatus.APPROVED,
                "quantity": 1000,
                "reorder_level": 200,
                "location": "A-02",
            },
            {
                "name": "Treasury Bond",
                "category": "Bonds",
                "description": "Lower-risk bond product for conservative portfolios.",
                "unit_price": Decimal("98.75"),
                "quality_status": Product.QualityStatus.REVIEW,
                "quantity": 200,
                "reorder_level": 250,
                "location": "B-03",
            },
            {
                "name": "Crypto Fund",
                "category": "Crypto",
                "description": "High-volatility digital asset basket fund.",
                "unit_price": Decimal("312.00"),
                "quality_status": Product.QualityStatus.FLAGGED,
                "quantity": 0,
                "reorder_level": 50,
                "location": "C-01",
            },
        ]

        for spec in product_specs:
            payload = spec.copy()
            quantity = payload.pop("quantity")
            reorder_level = payload.pop("reorder_level")
            location = payload.pop("location")
            product = Product.objects.create(created_by=users["agent@stockwise.com"], is_active=True, **payload)
            Stock.objects.create(
                product=product,
                quantity=quantity,
                reorder_level=reorder_level,
                location=location,
                status=Stock.Status.ACTIVE,
                updated_by=users["agent@stockwise.com"],
            )
            products[product.name] = product

        for stock in Stock.objects.select_related("product").filter(product__name__in=managed_product_names):
            StockMovement.objects.create(
                stock=stock,
                movement_type=StockMovement.MovementType.INCREASE,
                previous_quantity=0,
                quantity_change=stock.quantity,
                new_quantity=stock.quantity,
                notes="Seed opening stock",
                updated_by=users["agent@stockwise.com"],
            )

        market_stocks = {}
        market_stock_specs = [
            ("AAPL", "Apple Inc.", Decimal("178.72"), Decimal("2.34"), "Technology", MarketStock.Recommendation.BUY, 52_300_000, MarketStock.Status.ACTIVE),
            ("GOOGL", "Alphabet Inc.", Decimal("141.80"), Decimal("-0.52"), "Technology", MarketStock.Recommendation.HOLD, 28_100_000, MarketStock.Status.ACTIVE),
            ("MSFT", "Microsoft Corp.", Decimal("378.91"), Decimal("1.18"), "Technology", MarketStock.Recommendation.BUY, 35_700_000, MarketStock.Status.ACTIVE),
            ("TSLA", "Tesla Inc.", Decimal("248.42"), Decimal("3.75"), "Automotive", MarketStock.Recommendation.BUY, 98_200_000, MarketStock.Status.ACTIVE),
            ("AMZN", "Amazon.com", Decimal("185.07"), Decimal("-1.02"), "E-Commerce", MarketStock.Recommendation.HOLD, 41_500_000, MarketStock.Status.PAUSED),
            ("NVDA", "NVIDIA Corp.", Decimal("875.28"), Decimal("4.12"), "Technology", MarketStock.Recommendation.BUY, 62_700_000, MarketStock.Status.ACTIVE),
            ("META", "Meta Platforms", Decimal("502.30"), Decimal("-0.87"), "Technology", MarketStock.Recommendation.SELL, 16_400_000, MarketStock.Status.ACTIVE),
            ("JPM", "JPMorgan Chase", Decimal("198.45"), Decimal("0.65"), "Finance", MarketStock.Recommendation.HOLD, 11_200_000, MarketStock.Status.ACTIVE),
        ]
        for symbol, name, price, change, sector, recommendation, volume, status in market_stock_specs:
            stock = MarketStock.objects.create(
                symbol=symbol,
                name=name,
                current_price=price,
                change_percent=change,
                sector=sector,
                recommendation=recommendation,
                volume=volume,
                status=status,
                updated_by=users["agent@stockwise.com"],
            )
            market_stocks[symbol] = stock

        portfolio = Portfolio.objects.create(customer=users["customer@stockwise.com"])
        holding_specs = [
            ("AAPL", 25, Decimal("165.30")),
            ("MSFT", 10, Decimal("350.00")),
            ("TSLA", 15, Decimal("220.00")),
            ("NVDA", 5, Decimal("800.00")),
        ]
        for symbol, shares, avg_price in holding_specs:
            Holding.objects.create(
                portfolio=portfolio,
                stock=market_stocks[symbol],
                shares=shares,
                avg_price=avg_price,
            )

        today = timezone.localdate()
        orders = {}
        order_specs = [
            {
                "order_number": "ORD-001",
                "customer": users["customer@stockwise.com"],
                "product": products["Gold ETF"],
                "quantity": 10,
                "unit_price": Decimal("182.50"),
                "status": Order.Status.COMPLETED,
                "order_date": today - timedelta(days=4),
            },
            {
                "order_number": "ORD-002",
                "customer": users["customer@stockwise.com"],
                "product": products["S&P 500 Index"],
                "quantity": 5,
                "unit_price": Decimal("445.20"),
                "status": Order.Status.PENDING,
                "order_date": today - timedelta(days=3),
            },
            {
                "order_number": "ORD-003",
                "customer": users["customer@stockwise.com"],
                "product": products["Treasury Bond"],
                "quantity": 20,
                "unit_price": Decimal("98.75"),
                "status": Order.Status.PROCESSING,
                "order_date": today - timedelta(days=3),
            },
            {
                "order_number": "ORD-004",
                "customer": users["customer@stockwise.com"],
                "product": products["Crypto Fund"],
                "quantity": 3,
                "unit_price": Decimal("312.00"),
                "status": Order.Status.CANCELLED,
                "order_date": today - timedelta(days=5),
            },
        ]
        for spec in order_specs:
            order = Order.objects.create(**spec)
            orders[order.order_number] = order

        bills = {}
        bill_specs = [
            {
                "bill_number": "BILL-001",
                "customer": users["customer@stockwise.com"],
                "order": orders["ORD-001"],
                "created_by": users["agent@stockwise.com"],
                "amount": orders["ORD-001"].total_amount,
                "status": Bill.Status.PAID,
                "issued_on": today - timedelta(days=7),
                "due_date": today - timedelta(days=3),
                "paid_on": today - timedelta(days=2),
            },
            {
                "bill_number": "BILL-002",
                "customer": users["customer@stockwise.com"],
                "order": orders["ORD-002"],
                "created_by": users["agent@stockwise.com"],
                "amount": orders["ORD-002"].total_amount,
                "status": Bill.Status.PENDING,
                "issued_on": today - timedelta(days=4),
                "due_date": today + timedelta(days=3),
            },
            {
                "bill_number": "BILL-003",
                "customer": users["customer@stockwise.com"],
                "order": orders["ORD-003"],
                "created_by": users["agent@stockwise.com"],
                "amount": orders["ORD-003"].total_amount,
                "status": Bill.Status.OVERDUE,
                "issued_on": today - timedelta(days=12),
                "due_date": today - timedelta(days=5),
            },
            {
                "bill_number": "BILL-004",
                "customer": users["jane@stockwise.com"],
                "order": None,
                "created_by": users["agent@stockwise.com"],
                "amount": Decimal("936.00"),
                "status": Bill.Status.PAID,
                "issued_on": today - timedelta(days=10),
                "due_date": today - timedelta(days=4),
                "paid_on": today - timedelta(days=8),
            },
        ]
        for spec in bill_specs:
            bill = Bill.objects.create(**spec)
            bills[bill.bill_number] = bill

        Payment.objects.create(
            reference="PAY-00001",
            bill=bills["BILL-001"],
            customer=users["customer@stockwise.com"],
            amount=bills["BILL-001"].amount,
            method=Payment.Method.UPI,
            status=Payment.Status.COMPLETED,
            paid_at=timezone.now() - timedelta(days=2),
        )
        Payment.objects.create(
            reference="PAY-00002",
            bill=bills["BILL-004"],
            customer=users["jane@stockwise.com"],
            amount=bills["BILL-004"].amount,
            method=Payment.Method.CARD,
            status=Payment.Status.COMPLETED,
            paid_at=timezone.now() - timedelta(days=8),
        )

        self.stdout.write(self.style.SUCCESS("Demo data seeded successfully for frontend/backend sync."))
