import pytz

from django.utils import timezone

class GetUserTimezone:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        tzname = request.COOKIES.get('django_timezone')
        if tzname:
            try:
                timezone.activate(pytz.timezone(tzname))
            except Exception:
                timezone.activate(pytz.timezone('UTC'))
        else:
            timezone.deactivate()
        return self.get_response(request)