from django.apps import AppConfig

from config.db import DEFAULT_APP_AUTO_FIELD


class InventoryConfig(AppConfig):
    default_auto_field = DEFAULT_APP_AUTO_FIELD
    name = "apps.inventory"
    label = "inventory"
