from django.contrib import admin

from .models import CustomerProfile, Store

admin.site.register(Store)
admin.site.register(CustomerProfile)
