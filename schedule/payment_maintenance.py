import logging
from datetime import timedelta

import stripe
from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone

from .models import Appointment

logger = logging.getLogger(__name__)

PAYMENT_HOLD_TTL = timedelta(minutes=25)
REMINDER_WINDOW = timedelta(hours=24)
CANCEL_CUTOFF = timedelta(hours=1)


def _format_recipients(appointment: Appointment) -> list[str]:
    emails = [
        getattr(appointment.client, "email", None),
        getattr(appointment.professional, "email", None),
    ]
    return [email for email in emails if email]


def _send_email_safe(subject: str, message: str, recipients: list[str]) -> None:
    if not recipients:
        return
    sender = getattr(settings, "EMAIL_HOST_USER", None) or getattr(
        settings, "DEFAULT_FROM_EMAIL", ""
    )
    try:
        send_mail(subject, message, sender, recipients, fail_silently=False)
    except Exception as exc:
        logger.warning("Failed sending scheduling email (%s): %s", subject, exc)


def send_payment_reminders(now=None) -> int:
    now = now or timezone.now()
    lower_bound = now + CANCEL_CUTOFF
    upper_bound = now + REMINDER_WINDOW

    candidate_ids = list(
        Appointment.objects.filter(
            paid=False,
            payment_reminder_sent=False,
            start_time__gt=lower_bound,
            start_time__lte=upper_bound,
        ).values_list("id", flat=True)
    )

    sent_count = 0

    for appt_id in candidate_ids:
        payload = None

        with transaction.atomic():
            try:
                appt = (
                    Appointment.objects.select_for_update()
                    .select_related("client", "professional", "profession")
                    .get(pk=appt_id)
                )
            except Appointment.DoesNotExist:
                continue

            if appt.paid or appt.payment_reminder_sent:
                continue
            if not (lower_bound < appt.start_time <= upper_bound):
                continue

            appt.payment_reminder_sent = True
            appt.save(update_fields=["payment_reminder_sent"])

            recipients = _format_recipients(appt)
            start_str = appt.start_time.strftime("%a, %b %d at %H:%M UTC")
            payload = (
                recipients,
                "Payment reminder - Scheduling System",
                (
                    f"Reminder: your {appt.profession} appointment on {start_str} "
                    "is still unpaid. Unpaid appointments are auto-cancelled 1 hour before start."
                ),
            )

        if payload:
            recipients, subject, body = payload
            transaction.on_commit(
                lambda r=recipients, s=subject, b=body: _send_email_safe(s, b, r)
            )
            sent_count += 1

    return sent_count


def cancel_expired_unpaid_appointments(
    now=None,
    hold_ttl: timedelta = PAYMENT_HOLD_TTL,
    cutoff: timedelta = CANCEL_CUTOFF,
) -> int:
    now = now or timezone.now()
    deadline = now + cutoff

    candidate_ids = list(
        Appointment.objects.filter(paid=False, start_time__lte=deadline).values_list(
            "id", flat=True
        )
    )

    cancelled_count = 0

    for appt_id in candidate_ids:
        session_to_expire = None

        # Fase 1: bloqueo corto para validar hold y obtener session_id
        with transaction.atomic():
            try:
                appt = (
                    Appointment.objects.select_for_update()
                    .select_related("client", "professional", "profession")
                    .get(pk=appt_id)
                )
            except Appointment.DoesNotExist:
                continue

            if appt.paid or appt.start_time > deadline:
                continue

            if appt.payment_started_at and (now - appt.payment_started_at) < hold_ttl:
                continue

            session_to_expire = appt.stripe_checkout_session_id

        # Fase 2: expirar en Stripe fuera de la transacción
        if session_to_expire:
            try:
                stripe.checkout.Session.expire(session_to_expire)
            except Exception as exc:
                logger.debug(
                    "Stripe session %s could not be expired for appointment %s: %s",
                    session_to_expire,
                    appt_id,
                    exc,
                )

        # Fase 3: revalidar paid, borrar y programar correo post-commit
        payload = None
        with transaction.atomic():
            try:
                appt = (
                    Appointment.objects.select_for_update()
                    .select_related("client", "professional", "profession")
                    .get(pk=appt_id)
                )
            except Appointment.DoesNotExist:
                continue

            if appt.paid or appt.start_time > deadline:
                continue

            if appt.payment_started_at and (now - appt.payment_started_at) < hold_ttl:
                continue

            recipients = _format_recipients(appt)
            start_str = appt.start_time.strftime("%a, %b %d at %H:%M UTC")
            profession_name = str(appt.profession)

            appt.delete()
            cancelled_count += 1

            payload = (
                recipients,
                "Appointment cancelled - Scheduling System",
                (
                    f"Your {profession_name} appointment scheduled for {start_str} "
                    "was automatically cancelled due to missing payment."
                ),
            )

        if payload:
            recipients, subject, body = payload
            transaction.on_commit(
                lambda r=recipients, s=subject, b=body: _send_email_safe(s, b, r)
            )

    return cancelled_count


def run_payment_maintenance(now=None) -> dict[str, int]:
    now = now or timezone.now()
    reminders = send_payment_reminders(now=now)
    cancelled = cancel_expired_unpaid_appointments(now=now)
    return {"reminders_sent": reminders, "appointments_cancelled": cancelled}
