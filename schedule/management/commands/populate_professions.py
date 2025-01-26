from django.core.management.base import BaseCommand
from schedule.models import Profession

class Command(BaseCommand):
    help = 'Populate Professions'
    def handle(self, *args, **options):
        professions = ["Photographer", "General Doctor", "Lawyer", "Therapist", "Musician"]
        for profession in professions:
            Profession.objects.get_or_create(name=profession)

        self.stdout.write(self.style.SUCCESS('Successfully populated professions.'))
