from django.contrib.auth.backends import BaseBackend
from .models import Client, Professional


class ClientBackend(BaseBackend):
    def authenticate(self, email=None, password=None, **kwargs):
        try:
            user = Client.objects.get(username=email)
            print(user)
            if user.check_password(password):
                return user
        except Client.DoesNotExist:
            return None

    def get_user(self, user_id):
        try:
            return Client.objects.get(pk=user_id)
        except Client.DoesNotExist:
            return None

class ProfessionalBackend(BaseBackend):
    def authenticate(self, email=None, password=None, **kwargs):
        try:
            user = Professional.objects.get(username=email)
            print(user)
            if user.check_password(password):
                return user
        except Professional.DoesNotExist:
            return None

    def get_user(self, user_id):
        try:
            return Professional.objects.get(pk=user_id)
        except Professional.DoesNotExist:
            return None