from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import MarketProductViewSet, MarketStockViewSet, PortfolioViewSet

router = DefaultRouter()
router.register("stocks", MarketStockViewSet, basename="market-stock")
router.register("products", MarketProductViewSet, basename="market-product")
router.register("portfolios", PortfolioViewSet, basename="portfolio")
router.register("portfolio", PortfolioViewSet, basename="portfolio-alias")

urlpatterns = [
    path("", include(router.urls)),
]
