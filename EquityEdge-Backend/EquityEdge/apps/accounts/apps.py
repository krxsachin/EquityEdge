from django.apps import AppConfig

from config.db import DEFAULT_APP_AUTO_FIELD


class AccountsConfig(AppConfig):
    default_auto_field = DEFAULT_APP_AUTO_FIELD
    name = "apps.accounts"
    label = "accounts"
