from django.contrib import admin
from .models import *

from django.contrib.auth.admin import UserAdmin

admin.site.register(User, UserAdmin)

admin.site.register(listings)
admin.site.register(Category)
admin.site.register(comments)
admin.site.register(Bids)
