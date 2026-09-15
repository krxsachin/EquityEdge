from django.contrib import admin

from .models import Holding, MarketStock, Portfolio

admin.site.register(MarketStock)
admin.site.register(Portfolio)
admin.site.register(Holding)
