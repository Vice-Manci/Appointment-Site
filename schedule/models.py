from datetime import datetime
from zoneinfo import ZoneInfo

import pytz
from django.contrib.auth.models import AbstractUser, Group, Permission
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone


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
    price_per_hour = models.IntegerField(
        null=False,
        blank=False,
        default=15,
        validators=[MinValueValidator(0), MaxValueValidator(999)],
    )

    groups = models.ManyToManyField(Group, related_name="professional_set", blank=True)
    user_permissions = models.ManyToManyField(
        Permission, related_name="professional_permissions", blank=True
    )

    def clean(self):
        if self.start_working_hours >= self.end_working_hours:
            raise ValidationError("End working hours must be after start working hours")
        if (
            not (self.first_name or self.last_name)
            or len(self.first_name) <= 1
            or len(self.last_name) <= 1
        ):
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
        profession_list = ", ".join(
            [profession.name for profession in self.profession.all()]
        )
        return f"{self.first_name} {self.last_name} - {profession_list}"


class Client(AbstractUser):
    groups = models.ManyToManyField(Group, related_name="client_set", blank=True)
    user_permissions = models.ManyToManyField(
        Permission, related_name="client_permissions", blank=True
    )

    class Meta:
        verbose_name = "Client"
        verbose_name_plural = "Clients"

    def clean(self):
        if (
            not (self.first_name or self.last_name)
            or len(self.first_name) <= 1
            or len(self.last_name) <= 1
        ):
            raise ValidationError("First name or last name must be set")

    def super(self, *args, **kwargs):
        self.clean()
        self.save(*args, **kwargs)

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


class Appointment(models.Model):
    start_time = models.DateTimeField(
        verbose_name="Start time (in Local Time)",
        null=False,
        blank=False,
        default=False,
    )
    end_time = models.DateTimeField(
        verbose_name="End time (in Local Time)", null=False, blank=False, default=False
    )
    client = models.ForeignKey(Client, on_delete=models.CASCADE)
    professional = models.ForeignKey(Professional, on_delete=models.CASCADE)
    profession = models.ForeignKey(Profession, on_delete=models.CASCADE, null=True)

    # Payment states
    paid = models.BooleanField(default=False)
    payment_started_at = models.DateTimeField(null=True, blank=True)
    stripe_checkout_session_id = models.CharField(
        max_length=255, null=True, blank=True, db_index=True
    )
    payment_reminder_sent = models.BooleanField(default=False)

    def get_local_time(self):
        user_timezone = timezone.get_current_timezone()

        local_start_time = timezone.localtime(self.start_time, timezone=user_timezone)
        local_end_time = timezone.localtime(self.end_time, timezone=user_timezone)

        return [local_start_time, local_end_time]

    def clean(self):
        tz_value = self.professional.timezone
        if not isinstance(tz_value, str):
            raise ValidationError("Timezone must be a string.")
        try:
            professional_timezone = ZoneInfo(tz_value)
        except Exception:
            raise ValidationError(f"Invalid timezone: {tz_value}.")

        if self.start_time >= self.end_time:
            raise ValidationError("The start time must be before end time.")

        start_utc = self.start_time.astimezone(pytz.UTC)
        end_utc = self.end_time.astimezone(pytz.UTC)

        overlapping_appointments = (
            Appointment.objects.filter(
                professional=self.professional,
                start_time__lt=end_utc,
                end_time__gt=start_utc,
            )
            .exclude(pk=self.pk)
            .order_by("start_time")
        )

        if overlapping_appointments.exists():
            first_conflict_end = overlapping_appointments.first().end_time.astimezone(
                professional_timezone
            )
            raise ValidationError(
                "This appointment overlaps with another appointment. "
                f"The appointment must start after {first_conflict_end.strftime('%H:%M')}."
            )

        local_start_time = timezone.localtime(self.start_time, professional_timezone)
        local_end_time = timezone.localtime(self.end_time, professional_timezone)

        if local_start_time.minute != 0 or local_end_time.minute != 59:
            raise ValidationError(
                "Appointments must start on the hour (:00) and end at :59."
            )

        appointment_day = local_start_time.strftime("%A")
        if not self.professional.working_days.filter(day=appointment_day).exists():
            raise ValidationError(
                f"This professional doesn't work on {appointment_day}s."
            )

        local_start_pro = datetime.combine(
            local_start_time.date(), self.professional.start_working_hours
        ).replace(tzinfo=professional_timezone)
        local_end_pro = datetime.combine(
            local_end_time.date(), self.professional.end_working_hours
        ).replace(tzinfo=professional_timezone)

        utc_start_pro = local_start_pro.astimezone(pytz.UTC)
        utc_end_pro = local_end_pro.astimezone(pytz.UTC)

        if not (utc_start_pro <= start_utc and end_utc <= utc_end_pro):
            current_tz = timezone.get_current_timezone()
            raise ValidationError(
                "The appointment time is outside the professional's working hours "
                f"{utc_start_pro.astimezone(current_tz)} to "
                f"{utc_end_pro.astimezone(current_tz)}."
            )

        if not self.professional.profession.filter(pk=self.profession_id).exists():
            raise ValidationError(f"This professional is not a {self.profession}.")

        self.start_time = start_utc
        self.end_time = end_utc

    def super(self, *args, **kwargs):
        self.clean()
        self.save(*args, **kwargs)

    def duration(self) -> float:
        if self.start_time >= self.end_time:
            raise ValueError("The duration of the appointment cannot be negative.")
        else:
            duration = self.end_time - self.start_time
            return duration.total_seconds() / 60

    def billable_hours(self) -> int:
        minutes = self.duration()
        return max(1, int((minutes + 59) // 60))

    def __str__(self):
        return f"""Professional: {self.professional.first_name} {self.professional.last_name}.
        Date and time: {self.start_time.strftime("%a, %B %d")}.
        {self.start_time.strftime("%H:%M")} - {self.end_time.strftime("%H:%M")} UTC."""
