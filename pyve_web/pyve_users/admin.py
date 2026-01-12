from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from pyve_web.pyve_users.models import PyVEUserModel

admin.site.register(PyVEUserModel, UserAdmin)
