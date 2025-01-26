from django.contrib import admin
from .models import *

# Register your models here.


# To list on the admin site both roles
class ProfessionalAdmin(admin.ModelAdmin):
    model = Professional
    verbose_name = "Professional"
    verbose_name_plural = "Professionals"


class ClientAdmin(admin.ModelAdmin):
    model = Client
    verbose_name = "Client"
    verbose_name_plural = "Clients"


admin.site.register(Profession)
admin.site.register(Professional, ProfessionalAdmin)
admin.site.register(Client, ClientAdmin)
admin.site.register(Appointment)
admin.site.register(ProfessionalWorkingDay)
