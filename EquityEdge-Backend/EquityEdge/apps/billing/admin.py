from django.contrib import admin

from .models import Bill, Order, Payment

admin.site.register(Order)
admin.site.register(Bill)
admin.site.register(Payment)
