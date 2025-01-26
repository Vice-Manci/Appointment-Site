import pytz
from django.core.exceptions import ValidationError
from django.db import models
from django.contrib.auth.models import AbstractUser, Group, Permission
from django.utils import timezone
from django.core.validators import MaxValueValidator, MinValueValidator

from datetime import datetime
from zoneinfo import ZoneInfo


# Create your models here.
class Profession(models.Model):
    name = models.CharField(max_length=30, null=False, blank=False)

    def __str__(self):
        return self.name


# days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
class ProfessionalWorkingDay(models.Model):
    day = models.CharField(max_length=30, null=False, blank=False)

    def __str__(self):
        return self.day


class Professional(AbstractUser):
    profession = models.ManyToManyField(Profession)

    working_days = models.ManyToManyField(ProfessionalWorkingDay)
    start_working_hours = models.TimeField(null=False, blank=False)
    end_working_hours = models.TimeField(null=False, blank=False)
    timezone = models.CharField(max_length=30, null=False, blank=False, default="UTC")
    price_per_hour = models.IntegerField(null=False, blank=False, default=15,
                                         validators=[MinValueValidator(0), MaxValueValidator(999)])

    groups = models.ManyToManyField(
        Group, related_name="professional_set", blank=True)
    user_permissions = models.ManyToManyField(
        Permission, related_name="professional_permissions", blank=True)

    def clean(self):
        if self.start_working_hours >= self.end_working_hours:
            raise ValidationError("End working hours must be after start working hours")
        if not (self.first_name or self.last_name):
            raise ValidationError("First name or last name must be set")
        elif len(self.first_name) <= 1 or len(self.last_name) <= 1:
            raise ValidationError("First name or last name must be set")

    def super(self, *args, **kwargs):
        self.clean()
        self.save(*args, **kwargs)

    class Meta:
        verbose_name = "Professional"
        verbose_name_plural = "Professionals"

    def __str__(self):
        return str(self.username)

    def __repr__(self):
        profession_list = ', '.join(
            [profession.name for profession in self.profession.all()])
        return f"{self.first_name} {self.last_name} - {profession_list}"


class Client(AbstractUser):
    groups = models.ManyToManyField(
        Group, related_name="client_set", blank=True)
    user_permissions = models.ManyToManyField(
        Permission, related_name="client_permissions", blank=True)

    class Meta:
        verbose_name = "Client"
        verbose_name_plural = "Clients"

    def clean(self):
        if not (self.first_name or self.last_name):
            raise ValidationError("First name or last name must be set")
        elif len(self.first_name) <= 1 or len(self.last_name) <= 1:
            raise ValidationError("First name or last name must be set")

    def super(self, *args, **kwargs):
        self.clean()
        self.save(*args, **kwargs)

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


class Appointment(models.Model):
    start_time = models.DateTimeField(verbose_name="Start time (in Local Time)", null=False, blank=False, default=False)
    end_time = models.DateTimeField(verbose_name="End time (in Local Time)", null=False, blank=False, default=False)
    client = models.ForeignKey(Client, on_delete=models.CASCADE)
    professional = models.ForeignKey(Professional, on_delete=models.CASCADE)
    profession = models.ForeignKey(Profession, on_delete=models.CASCADE, null=True)
    paid = models.BooleanField(default=False)

    def get_local_time(self):
        user_timezone = timezone.get_current_timezone()

        local_start_time = timezone.localtime(self.start_time, timezone=user_timezone)
        local_end_time = timezone.localtime(self.end_time, timezone=user_timezone)

        return [local_start_time, local_end_time]

    def clean(self):
        try:
            professional_timezone = ZoneInfo(self.professional.timezone)
        except TypeError:
            if self.professional.timezone is not str:
                raise ValidationError(f"Timezone must be a string.")
        except Exception:
            raise ValidationError(f"Invalid timezone: {self.professional.timezone}.")

        # Check for negative duration appointments
        if self.start_time >= self.end_time:
            raise ValidationError("The start time must be before end time.")

        # Check for overlapping appointments
        overlapping_appointments = Appointment.objects.filter(
            professional=self.professional,
            start_time__lte=self.start_time.astimezone(pytz.UTC),
            end_time__gte=self.end_time.astimezone(pytz.UTC)
        ).exclude(pk=self.pk)

        if overlapping_appointments.exists():
            raise ValidationError(f"""This appointment overlaps with another appointment. 
            The appointment must start after {overlapping_appointments.first().end_time.strftime('%H:%M')}.""")

        local_start_time = timezone.localtime(self.start_time, timezone=professional_timezone)
        local_end_time = timezone.localtime(self.end_time, timezone=professional_timezone)


        # Convert both start and end time to UTC
        utc_start_time = local_start_time.astimezone(pytz.UTC)
        utc_end_time = local_end_time.astimezone(pytz.UTC)

        # Combine the UTC appointment day with the professional's `start_working_hours` (time object)
        local_start_professional = datetime.combine(local_start_time, self.professional.start_working_hours, tzinfo=professional_timezone)
        local_end_professional = datetime.combine(local_end_time, self.professional.end_working_hours, tzinfo=professional_timezone)
        appointment_day = local_start_time.strftime("%A")


        # Convert the localized start time to UTC
        utc_start_professional = local_start_professional.astimezone(pytz.UTC)
        utc_end_professional = local_end_professional.astimezone(pytz.UTC)

        if not self.professional.working_days.filter(day=appointment_day).exists():
            raise ValidationError(f"This professional doesn't work on {appointment_day}s.")

        if not (utc_start_professional <=
                utc_start_time <=
                utc_end_professional) or not (utc_start_professional <=
                                              utc_end_time <=
                                              utc_end_professional):
            print(f"Current tz: {timezone.get_current_timezone()}")
            raise ValidationError(
                f"""The appointment time is outside the professional's working hours 
 {utc_start_professional.astimezone(timezone.get_current_timezone())} to 
 {utc_end_professional.astimezone(timezone.get_current_timezone())}.""")

        # Check profession for the appointment
        if not self.professional.profession.filter(name=self.profession).exists():
            raise ValidationError(f"This professional is not a {self.profession}.")

        # Store the times in UTC
        self.start_time = utc_start_time
        self.end_time = utc_end_time
        print("Finished")

    def super(self, *args, **kwargs):
        self.clean()
        self.save(*args, **kwargs)

    def duration(self):
        if self.start_time >= self.end_time:
            raise ValueError("The duration of the appointment cannot be negative.")
        else:
            duration = self.end_time - self.start_time
            return duration.total_seconds() / 60

    def __str__(self):
        return f"""Professional: {self.professional.first_name} {self.professional.last_name}.
        Date and time: {self.start_time.strftime('%a, %B %d')}. 
        {self.start_time.strftime('%H:%M')} - {self.end_time.strftime('%H:%M')} UTC."""
