from django.core.management.base import BaseCommand
from schedule.models import ProfessionalWorkingDay

class Command(BaseCommand):
    help = 'Populate working days'
    def handle(self, *args, **kwargs):
        days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        for day in days:
            ProfessionalWorkingDay.objects.get_or_create(day=day)

        self.stdout.write(self.style.SUCCESS('Successfully populated working days.'))