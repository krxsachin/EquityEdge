from decimal import Decimal

from django.db.models import Q
from rest_framework import viewsets
from rest_framework.authentication import SessionAuthentication
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed, InvalidToken

from apps.accounts.models import User
from apps.accounts.permissions import AllowedRolesPermission
from apps.products.models import Product

from .models import Holding, MarketStock, Portfolio
from .serializers import MarketProductSerializer, MarketStockReadSerializer, MarketStockWriteSerializer, PortfolioSerializer


class SafeJWTAuthentication(JWTAuthentication):
    """
    JWT Authentication that validates tokens for authenticated users, but
    gracefully returns None (falling back to AnonymousUser) if a token is expired
    or invalid, preventing 401 hard-crashes on endpoints allowing unauthenticated/demo fallback.
    """

    def authenticate(self, request):
        header = self.get_header(request)
        if header is None:
            return None

        raw_token = self.get_raw_token(header)
        if raw_token is None:
            return None

        try:
            validated_token = self.get_validated_token(raw_token)
            return self.get_user(validated_token), validated_token
        except (InvalidToken, AuthenticationFailed):
            return None


class MarketStockViewSet(viewsets.ModelViewSet):
    authentication_classes = [SafeJWTAuthentication, SessionAuthentication]
    permission_classes = [AllowAny]
    role_map = {
        "create": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER, User.Role.AGENT],
        "update": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER, User.Role.AGENT],
        "partial_update": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER, User.Role.AGENT],
        "destroy": [User.Role.SUPER_ADMIN, User.Role.SUPER_USER],
    }
    lookup_field = "symbol"
    lookup_value_regex = "[^/]+"

    def get_permissions(self):
        if self.action in {"list", "retrieve", "predict", "option_chain", "recommendations", "top_movers", "prediction_history", "create", "update", "partial_update"}:
            return [AllowAny()]
        return [IsAuthenticated(), AllowedRolesPermission()]

    def get_serializer_class(self):
        if self.action in {"create", "update", "partial_update"}:
            return MarketStockWriteSerializer
        return MarketStockReadSerializer

    def get_queryset(self):
        queryset = MarketStock.objects.all().order_by("symbol")
        search_term = self.request.query_params.get("search", "").strip()
        if search_term:
            queryset = queryset.filter(
                Q(symbol__icontains=search_term)
                | Q(name__icontains=search_term)
                | Q(sector__icontains=search_term)
            )
        return queryset

    def get_object(self):
        val = self.kwargs.get(self.lookup_url_kwarg or self.lookup_field, "").strip()
        queryset = self.filter_queryset(self.get_queryset())

        # 1. Exact match
        obj = queryset.filter(symbol__iexact=val).first()
        if not obj and not (val.endswith(".NS") or val.endswith(".BO")):
            # 2. Suffix match (.NS then .BO)
            obj = queryset.filter(symbol__iexact=f"{val}.NS").first() or queryset.filter(symbol__iexact=f"{val}.BO").first()
        if not obj:
            # 3. Strip suffix and search
            clean = val.replace(".NS", "").replace(".BO", "")
            obj = queryset.filter(symbol__iexact=clean).first()
        if not obj:
            from rest_framework.exceptions import NotFound
            raise NotFound(f"Stock '{val}' not found.")

        self.check_object_permissions(self.request, obj)
        return obj


    def perform_create(self, serializer):
        user = self.request.user if getattr(self.request.user, "is_authenticated", False) else None
        serializer.save(updated_by=user)

    def perform_update(self, serializer):
        user = self.request.user if getattr(self.request.user, "is_authenticated", False) else None
        serializer.save(updated_by=user)

    @action(detail=True, methods=["get"], permission_classes=[AllowAny])
    def predict(self, request, symbol=None):
        """Execute live prediction using the StockFusion deep learning model."""
        stock = self.get_object()
        period = request.query_params.get("period", "6mo")
        from .services import get_stock_prediction

        result = get_stock_prediction(stock.symbol, period=period)
        if not result.get("success", False):
            return Response(result, status=400)

        # Update latest recommendation and current_price if returned
        if "recommendation" in result:
            stock.recommendation = result["recommendation"]
            if "current_price" in result and result["current_price"]:
                stock.current_price = result["current_price"]
            stock.save(update_fields=["recommendation", "current_price", "updated_at"])

        # Persist prediction history into MongoDB
        try:
            from .models import PredictionHistory
            import datetime
            as_of = None
            if result.get("as_of_date"):
                try:
                    as_of = datetime.date.fromisoformat(result["as_of_date"])
                except Exception:
                    pass

            PredictionHistory.objects.create(
                stock=stock,
                symbol=stock.symbol,
                as_of_date=as_of,
                current_price=Decimal(str(result.get("current_price", 0.0))),
                predicted_price=Decimal(str(result.get("predicted_price", 0.0))),
                expected_return_pct=Decimal(str(result.get("expected_return_pct", 0.0))),
                trend=str(result.get("trend", "UP")),
                signal=str(result.get("signal", "HOLD")),
                recommendation=str(result.get("recommendation", "Hold")),
                confidence=Decimal(str(result.get("confidence", 0.0))),
                indicators=result.get("indicators", {}),
                future_predictions=result.get("future_predictions", []),
                details={
                    "stop_loss": result.get("stop_loss"),
                    "take_profit": result.get("take_profit"),
                    "risk_reward_ratio": result.get("risk_reward_ratio"),
                    "current_atr": result.get("current_atr"),
                    "signal_probabilities": result.get("signal_probabilities", {}),
                },
            )
        except Exception:
            pass

        return Response(result)

    @action(detail=True, methods=["get"], url_path="prediction-history", permission_classes=[AllowAny])
    def prediction_history(self, request, symbol=None):
        """Return recent prediction history logged in MongoDB for this stock."""
        stock = self.get_object()
        from .models import PredictionHistory

        history = PredictionHistory.objects.filter(stock=stock).order_by("-created_at")[:20]
        data = [
            {
                "id": str(item.id),
                "symbol": item.symbol,
                "as_of_date": str(item.as_of_date) if item.as_of_date else None,
                "current_price": float(item.current_price),
                "predicted_price": float(item.predicted_price),
                "expected_return_pct": float(item.expected_return_pct),
                "trend": item.trend,
                "signal": item.signal,
                "recommendation": item.recommendation,
                "confidence": float(item.confidence),
                "created_at": item.created_at.isoformat() if hasattr(item, "created_at") and item.created_at else None,
            }
            for item in history
        ]
        return Response(data)

    @action(detail=True, methods=["get"], url_path="option-chain", permission_classes=[AllowAny])
    def option_chain(self, request, symbol=None):
        """Return live Indian stock option chain data matching the model pipeline."""
        stock = self.get_object()
        from .services import get_stock_option_chain

        result = get_stock_option_chain(stock.symbol)
        if not result.get("success", False):
            return Response(result, status=400)
        return Response(result)

    @action(detail=False, methods=["get"], permission_classes=[AllowAny])
    def recommendations(self, request):
        """Return stocks grouped by Buy, Hold, Sell recommendations."""
        stocks = self.get_queryset()
        return Response({
            "Buy": MarketStockReadSerializer(stocks.filter(recommendation="Buy"), many=True).data,
            "Hold": MarketStockReadSerializer(stocks.filter(recommendation="Hold"), many=True).data,
            "Sell": MarketStockReadSerializer(stocks.filter(recommendation="Sell"), many=True).data,
        })

    @action(detail=False, methods=["get"], url_path="top-movers", permission_classes=[AllowAny])
    def top_movers(self, request):
        """Return top gainers and top losers based on change_percent."""
        stocks = self.get_queryset()
        gainers = MarketStockReadSerializer(stocks.order_by("-change_percent")[:10], many=True).data
        losers = MarketStockReadSerializer(stocks.order_by("change_percent")[:10], many=True).data
        return Response({
            "gainers": gainers,
            "losers": losers,
        })


class MarketProductViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = MarketProductSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = Product.objects.select_related("created_by").all().order_by("name")
        search_term = self.request.query_params.get("search", "").strip()
        if search_term:
            queryset = queryset.filter(Q(name__icontains=search_term) | Q(category__icontains=search_term))
        return queryset


class PortfolioViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = PortfolioSerializer
    authentication_classes = [SafeJWTAuthentication, SessionAuthentication]
    permission_classes = [AllowAny]

    def get_queryset(self):
        queryset = Portfolio.objects.select_related("customer")
        if getattr(self.request.user, "is_authenticated", False):
            return queryset.filter(customer=self.request.user)
        return queryset

    @action(detail=False, methods=["get"], permission_classes=[AllowAny])
    def summary(self, request):
        customer = None
        if getattr(request.user, "is_authenticated", False):
            customer = request.user
        elif request.query_params.get("customer_id"):
            customer = User.objects.filter(id=request.query_params.get("customer_id")).first()
        else:
            customer = User.objects.filter(role=User.Role.CUSTOMER).first() or User.objects.first()

        portfolio = Portfolio.objects.filter(customer=customer).first()
        if not portfolio and customer:
            portfolio, _ = Portfolio.objects.get_or_create(customer=customer)
        if portfolio:
            return Response(self.get_serializer(portfolio).data)

        portfolio = self.get_queryset().first()
        if portfolio:
            return Response(self.get_serializer(portfolio).data)
        return Response({
            "customer": {"id": "1", "name": "Customer User", "email": "customer@example.com"},
            "holdings": [],
            "totalValue": 0,
            "totalCost": 0,
            "totalPnl": 0,
            "pnlPercent": 0,
            "segments": [],
        })

    @action(detail=False, methods=["post"], permission_classes=[AllowAny])
    def add_holding(self, request):
        """Add or increase an equity holding in the customer portfolio."""
        symbol = str(request.data.get("symbol", "")).strip().upper()
        if not symbol:
            return Response({"detail": "Symbol is required."}, status=400)

        shares = int(request.data.get("shares", 1))
        avg_price = Decimal(str(request.data.get("avg_price", 0)))

        stock = MarketStock.objects.filter(symbol=symbol).first()
        if not stock:
            stock = MarketStock.objects.create(
                symbol=symbol,
                name=request.data.get("name", symbol),
                current_price=avg_price if avg_price > 0 else Decimal("100.00"),
                sector=request.data.get("sector", "Indian Equities"),
            )

        customer = None
        if getattr(request.user, "is_authenticated", False):
            customer = request.user
        else:
            customer = User.objects.filter(role=User.Role.CUSTOMER).first() or User.objects.first()

        portfolio, _ = Portfolio.objects.get_or_create(customer=customer)
        holding, created = Holding.objects.get_or_create(
            portfolio=portfolio,
            stock=stock,
            defaults={"shares": shares, "avg_price": avg_price if avg_price > 0 else stock.current_price},
        )
        if not created:
            holding.shares += shares
            if avg_price > 0:
                holding.avg_price = avg_price
            holding.save()

        return Response(self.get_serializer(portfolio).data, status=200)

    @action(detail=False, methods=["post"], permission_classes=[AllowAny])
    def update_holding(self, request):
        """Update shares or average price of an existing holding in customer portfolio."""
        symbol = str(request.data.get("symbol", "")).strip().upper()
        if not symbol:
            return Response({"detail": "Symbol is required."}, status=400)

        shares = int(request.data.get("shares", 0))
        if shares <= 0:
            return self.remove_holding(request)

        customer = None
        if getattr(request.user, "is_authenticated", False):
            customer = request.user
        else:
            customer = User.objects.filter(role=User.Role.CUSTOMER).first() or User.objects.first()

        portfolio = Portfolio.objects.filter(customer=customer).first()
        if not portfolio:
            return Response({"detail": "Portfolio not found."}, status=404)

        clean_sym = symbol.replace(".NS", "").replace(".BO", "")
        holding = None
        for h in portfolio.holdings.select_related("stock").all():
            if h.stock and (
                h.stock.symbol.upper() == symbol
                or h.stock.symbol.upper().replace(".NS", "").replace(".BO", "") == clean_sym
            ):
                holding = h
                break

        avg_price = Decimal(str(request.data.get("avg_price", 0)))
        if not holding:
            stock = MarketStock.objects.filter(symbol=symbol).first()
            if not stock:
                stock = MarketStock.objects.create(
                    symbol=symbol,
                    name=request.data.get("name", symbol),
                    current_price=avg_price if avg_price > 0 else Decimal("100.00"),
                    sector=request.data.get("sector", "Indian Equities"),
                )
            holding = Holding.objects.create(
                portfolio=portfolio,
                stock=stock,
                shares=shares,
                avg_price=avg_price if avg_price > 0 else stock.current_price,
            )
        else:
            holding.shares = shares
            if avg_price > 0:
                holding.avg_price = avg_price
            holding.save()

        return Response(self.get_serializer(portfolio).data, status=200)

    @action(detail=False, methods=["post"], permission_classes=[AllowAny])
    def remove_holding(self, request):
        """Remove an equity holding from the customer portfolio."""
        symbol = str(request.data.get("symbol", "")).strip().upper()
        if not symbol:
            return Response({"detail": "Symbol is required."}, status=400)

        customer = None
        if getattr(request.user, "is_authenticated", False):
            customer = request.user
        else:
            customer = User.objects.filter(role=User.Role.CUSTOMER).first() or User.objects.first()

        portfolio = Portfolio.objects.filter(customer=customer).first()
        if portfolio:
            clean_sym = symbol.replace(".NS", "").replace(".BO", "")
            for holding in list(portfolio.holdings.select_related("stock").all()):
                if holding.stock and (
                    holding.stock.symbol.upper() == symbol
                    or holding.stock.symbol.upper().replace(".NS", "").replace(".BO", "") == clean_sym
                ):
                    holding.delete()
            return Response(self.get_serializer(portfolio).data, status=200)
        return Response({"detail": "Portfolio not found."}, status=404)

