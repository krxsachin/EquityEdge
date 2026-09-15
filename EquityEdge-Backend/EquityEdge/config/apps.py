from django.contrib.admin.apps import AdminConfig
from django.contrib.auth.apps import AuthConfig
from django.contrib.contenttypes.apps import ContentTypesConfig

from .db import DEFAULT_CONTRIB_AUTO_FIELD


class MongoAdminConfig(AdminConfig):
    default_auto_field = DEFAULT_CONTRIB_AUTO_FIELD


class MongoAuthConfig(AuthConfig):
    default_auto_field = DEFAULT_CONTRIB_AUTO_FIELD


class MongoContentTypesConfig(ContentTypesConfig):
    default_auto_field = DEFAULT_CONTRIB_AUTO_FIELD
