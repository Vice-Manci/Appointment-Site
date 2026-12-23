import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import time, timedelta
from unittest.mock import MagicMock, patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import OperationalError, close_old_connections, connection
from django.test import Client as TestClient
from django.test import TestCase, TransactionTestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from schedule.models import (
    Appointment,
    Profession,
    Professional,
)
from schedule.models import Client as ClientProfile
from schedule.payment_maintenance import (
    PAYMENT_HOLD_TTL,
    cancel_expired_unpaid_appointments,
    send_payment_reminders,
)


def _set_sqlite_busy_timeout(ms: int = 15000):
    if connection.vendor == "sqlite":
        with connection.cursor() as cursor:
            cursor.execute(f"PRAGMA busy_timeout = {ms};")


@override_settings(SESSION_ENGINE="django.contrib.sessions.backends.signed_cookies")
class CreateCheckoutSessionConcurrencyTests(TransactionTestCase):
    reset_sequences = True

    def setUp(self):
        User = get_user_model()
        self.auth_user = User.objects.create_user(
            username="cliente_conc",
            email="cliente_conc@example.com",
            password="secret",
        )
        self.profession = Profession.objects.create(name="Doctor")
        self.client_profile = ClientProfile.objects.create(
            first_name="Cliente",
            last_name="Prueba",
            username="cliente_conc",
            email="cliente_conc@example.com",
        )
        self.pro_profile = Professional.objects.create(
            first_name="Pro",
            last_name="Prueba",
            username="pro_conc",
            email="pro_conc@example.com",
            start_working_hours=time(9, 0, 0),
            end_working_hours=time(17, 0, 0),
            timezone="UTC",
        )
        self.pro_profile.profession.add(self.profession)

        self.now = timezone.now()
        self.url_name = "create_checkout_session"

    def _make_appointment(self, **overrides):
        defaults = {
            "client": self.client_profile,
            "professional": self.pro_profile,
            "profession": self.profession,
            "start_time": self.now + timedelta(hours=4),
            "end_time": self.now + timedelta(hours=4, minutes=59),
            "paid": False,
            "payment_reminder_sent": False,
            "payment_started_at": None,
            "stripe_checkout_session_id": None,
        }
        defaults.update(overrides)
        return Appointment.objects.create(**defaults)

    def _post_checkout(self, appt_id: int, barrier: threading.Barrier):
        close_old_connections()
        _set_sqlite_busy_timeout()
        client = TestClient()
        client.force_login(
            self.auth_user,
            backend="django.contrib.auth.backends.ModelBackend",
        )
        url = reverse(self.url_name, kwargs={"appointment_id": appt_id})
        try:
            barrier.wait(timeout=15)
            return client.post(url)
        finally:
            close_old_connections()

    @patch("schedule.views.stripe.checkout.Session.create")
    @patch("schedule.views.stripe.checkout.Session.retrieve")
    def test_concurrent_clicks_reuse_active_hold_without_creating_new_session(
        self, mock_retrieve, mock_create
    ):
        appt = self._make_appointment(
            stripe_checkout_session_id="cs_hold_active",
            payment_started_at=self.now - timedelta(minutes=3),
        )
        existing_session = MagicMock()
        existing_session.status = "open"
        existing_session.url = "https://checkout.stripe.com/c/pay/cs_hold_active"
        mock_retrieve.return_value = existing_session

        barrier = threading.Barrier(2)
        with ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(self._post_checkout, appt.pk, barrier)
            f2 = pool.submit(self._post_checkout, appt.pk, barrier)
            r1, r2 = f1.result(), f2.result()

        self.assertIn(r1.status_code, (302, 303))
        self.assertIn(r2.status_code, (302, 303))
        self.assertEqual(r1["Location"], existing_session.url)
        self.assertEqual(r2["Location"], existing_session.url)
        mock_create.assert_not_called()

        appt.refresh_from_db()
        self.assertEqual(appt.stripe_checkout_session_id, "cs_hold_active")

    @patch("schedule.views.stripe.checkout.Session.create")
    def test_duplicate_clicks_without_hold_converge_to_single_saved_session(
        self, mock_create
    ):
        appt = self._make_appointment()
        counter = {"n": 0}
        lock = threading.Lock()

        def fake_create(**kwargs):
            with lock:
                counter["n"] += 1
                idx = counter["n"]
            session = MagicMock()
            session.id = f"cs_race_{idx}"
            session.url = f"https://checkout.stripe.com/c/pay/cs_race_{idx}"
            return session

        mock_create.side_effect = fake_create

        barrier = threading.Barrier(2)
        with ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(self._post_checkout, appt.pk, barrier)
            f2 = pool.submit(self._post_checkout, appt.pk, barrier)
            r1, r2 = f1.result(), f2.result()

        self.assertIn(r1.status_code, (302, 303))
        self.assertIn(r2.status_code, (302, 303))

        appt.refresh_from_db()
        self.assertIn(appt.stripe_checkout_session_id, {"cs_race_1", "cs_race_2"})
        self.assertIsNotNone(appt.payment_started_at)
        self.assertNotIn("login", r1["Location"].lower())
        self.assertNotIn("login", r2["Location"].lower())
        self.assertGreaterEqual(mock_create.call_count, 1)

    @patch("schedule.payment_maintenance.send_mail")
    @patch("schedule.payment_maintenance.stripe.checkout.Session.expire")
    @patch("schedule.views.stripe.checkout.Session.create")
    def test_sqlite_lock_contention_between_checkout_and_maintenance(
        self, mock_create, mock_expire, mock_send_mail
    ):
        appt_checkout = self._make_appointment(start_time=self.now + timedelta(hours=3))
        appt_expired = self._make_appointment(
            start_time=self.now + timedelta(minutes=20),
            payment_started_at=self.now - timedelta(hours=2),
            stripe_checkout_session_id="cs_old",
        )

        created = MagicMock()
        created.id = "cs_new_lock"
        created.url = "https://checkout.stripe.com/c/pay/cs_new_lock"
        mock_create.return_value = created

        barrier = threading.Barrier(2)

        def run_maintenance():
            close_old_connections()
            _set_sqlite_busy_timeout()
            try:
                barrier.wait(timeout=15)
                return cancel_expired_unpaid_appointments(now=self.now)
            finally:
                close_old_connections()

        errors = []
        with ThreadPoolExecutor(max_workers=2) as pool:
            f_checkout = pool.submit(self._post_checkout, appt_checkout.pk, barrier)
            f_maint = pool.submit(run_maintenance)
            try:
                res_checkout = f_checkout.result()
                cancelled_count = f_maint.result()
            except OperationalError as exc:
                errors.append(exc)
                res_checkout = None
                cancelled_count = 0
        for e in errors:
            if not "database table is locked" in str(e):
                self.assertEqual(errors, [])
            else:
                print("Dumbass you're still using SQLite")
        locked = any("database table is locked" in str(e).lower() for e in errors)
        if res_checkout is not None:
            self.assertIn(res_checkout.status_code, (200, 302, 303))
        self.assertLessEqual(cancelled_count, 1)
        if not locked:
            self.assertFalse(Appointment.objects.filter(pk=appt_expired.pk).exists())

        if res_checkout is not None:
            self.assertNotIn("login", res_checkout.get("Location", "").lower())


class PaymentMaintenanceAndWebhookTests(TestCase):
    def setUp(self):
        self.profession = Profession.objects.create(name="Doctor")
        self.client_profile = ClientProfile.objects.create(
            first_name="Cliente",
            last_name="Prueba",
            username="cliente",
            email="cliente@example.com",
        )
        self.pro_profile = Professional.objects.create(
            first_name="Pro",
            last_name="Prueba",
            username="pro",
            email="pro@example.com",
            start_working_hours=time(9, 0, 0),
            end_working_hours=time(17, 0, 0),
            timezone="UTC",
        )
        self.pro_profile.profession.add(self.profession)
        self.now = timezone.now()

    def _make_appointment(self, **overrides):
        defaults = {
            "client": self.client_profile,
            "professional": self.pro_profile,
            "profession": self.profession,
            "start_time": self.now + timedelta(hours=3),
            "end_time": self.now + timedelta(hours=3, minutes=59),
            "paid": False,
            "payment_reminder_sent": False,
            "payment_started_at": None,
            "stripe_checkout_session_id": None,
        }
        defaults.update(overrides)
        return Appointment.objects.create(**defaults)

    @patch("schedule.payment_maintenance.send_mail")
    def test_send_payment_reminders_marks_sent_once(self, mock_send_mail):
        in_window = self._make_appointment(start_time=self.now + timedelta(hours=5))
        too_far = self._make_appointment(start_time=self.now + timedelta(hours=30))
        too_close = self._make_appointment(start_time=self.now + timedelta(minutes=30))

        with self.captureOnCommitCallbacks(execute=True):
            sent_first = send_payment_reminders(now=self.now)
        with self.captureOnCommitCallbacks(execute=True):
            sent_second = send_payment_reminders(now=self.now)

        in_window.refresh_from_db()
        too_far.refresh_from_db()
        too_close.refresh_from_db()

        self.assertEqual(sent_first, 1)
        self.assertEqual(sent_second, 0)
        self.assertTrue(in_window.payment_reminder_sent)
        self.assertFalse(too_far.payment_reminder_sent)
        self.assertFalse(too_close.payment_reminder_sent)
        self.assertEqual(mock_send_mail.call_count, 1)

    @patch("schedule.payment_maintenance.send_mail")
    @patch("schedule.payment_maintenance.stripe.checkout.Session.expire")
    def test_cancel_respects_active_hold_and_cancels_after_ttl(
        self, mock_expire, mock_send_mail
    ):
        active_hold_appt = self._make_appointment(
            start_time=self.now + timedelta(minutes=40),
            payment_started_at=self.now - timedelta(minutes=5),
            stripe_checkout_session_id="cs_active",
        )
        expired_hold_appt = self._make_appointment(
            start_time=self.now + timedelta(minutes=30),
            payment_started_at=self.now - PAYMENT_HOLD_TTL - timedelta(minutes=1),
            stripe_checkout_session_id="cs_expired",
        )
        paid_appt = self._make_appointment(
            start_time=self.now + timedelta(minutes=20),
            paid=True,
        )

        with self.captureOnCommitCallbacks(execute=True):
            cancelled = cancel_expired_unpaid_appointments(now=self.now)

        self.assertEqual(cancelled, 1)
        self.assertTrue(Appointment.objects.filter(pk=active_hold_appt.pk).exists())
        self.assertFalse(Appointment.objects.filter(pk=expired_hold_appt.pk).exists())
        self.assertTrue(Appointment.objects.filter(pk=paid_appt.pk).exists())
        mock_expire.assert_called_once_with("cs_expired")
        self.assertEqual(mock_send_mail.call_count, 1)

    @override_settings(STRIPE_WEBHOOK_SECRET="whsec_test")
    @patch("schedule.views.stripe.Webhook.construct_event")
    @patch("schedule.views.stripe.checkout.Session.retrieve")
    def test_webhook_completed_is_idempotent_and_clears_hold(
        self, mock_retrieve, mock_construct
    ):
        appt = self._make_appointment(
            payment_started_at=self.now - timedelta(minutes=2),
            stripe_checkout_session_id="cs_paid_1",
        )
        mock_construct.return_value = {
            "type": "checkout.session.completed",
            "data": {"object": {"id": "cs_paid_1"}},
        }
        mock_retrieve.return_value = {
            "id": "cs_paid_1",
            "payment_status": "paid",
            "metadata": {"appointment": str(appt.pk), "user_timezone": "UTC"},
        }

        url = reverse("stripe_webhook")
        res1 = self.client.post(url, data="{}", content_type="application/json")
        res2 = self.client.post(url, data="{}", content_type="application/json")

        appt.refresh_from_db()
        self.assertEqual(res1.status_code, 200)
        self.assertEqual(res2.status_code, 200)
        self.assertTrue(appt.paid)
        self.assertIsNone(appt.payment_started_at)

    @override_settings(STRIPE_WEBHOOK_SECRET="whsec_test")
    @patch("schedule.views.stripe.Webhook.construct_event")
    @patch("schedule.views.send_mail")
    def test_webhook_expired_clears_hold_and_cancels_if_within_cutoff(
        self, mock_send_mail, mock_construct
    ):
        appt = self._make_appointment(
            start_time=self.now + timedelta(minutes=30),
            payment_started_at=self.now - timedelta(minutes=20),
            stripe_checkout_session_id="cs_exp_1",
        )
        mock_construct.return_value = {
            "type": "checkout.session.expired",
            "data": {
                "object": {
                    "id": "cs_exp_1",
                    "metadata": {"appointment": str(appt.pk)},
                }
            },
        }

        url = reverse("stripe_webhook")
        with self.captureOnCommitCallbacks(execute=True):
            res = self.client.post(url, data="{}", content_type="application/json")

        self.assertEqual(res.status_code, 200)
        still_exists = Appointment.objects.filter(pk=appt.pk).first()
        self.assertIsNone(
            still_exists,
            msg=(
                f"La cita no se borró tras checkout.session.expired: "
                f"paid={still_exists.paid if still_exists else None}, "
                f"payment_started_at={still_exists.payment_started_at if still_exists else None}, "
                f"session_id={still_exists.stripe_checkout_session_id if still_exists else None}"
            ),
        )


from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from schedule.models import (
    Appointment,
    Client,
    Profession,
    Professional,
    ProfessionalWorkingDay,
)
from schedule.util import attach_contiguous_block_counts


class AppointmentCleanAndBlocksTests(TestCase):
    def setUp(self):
        self.tz_name = "America/Santiago"
        self.tz = ZoneInfo(self.tz_name)

        self.prof_psych = Profession.objects.create(name="Psychology")
        self.prof_other = Profession.objects.create(name="Nutrition")

        self.monday = ProfessionalWorkingDay.objects.create(day="Monday")
        self.tuesday = ProfessionalWorkingDay.objects.create(day="Tuesday")

        self.professional = Professional.objects.create_user(
            username="pro_ana",
            password="secret",
            first_name="Ana",
            last_name="Soto",
            email="ana@example.com",
            start_working_hours=datetime.strptime("09:00", "%H:%M").time(),
            end_working_hours=datetime.strptime("18:00", "%H:%M").time(),
            timezone=self.tz_name,
            price_per_hour=50,
        )
        self.professional.profession.add(self.prof_psych)
        self.professional.working_days.add(self.monday)

        self.client_user = Client.objects.create_user(
            username="cli_luis",
            password="secret",
            first_name="Luis",
            last_name="Paz",
            email="luis@example.com",
        )

    def _aware_local(self, year, month, day, hour, minute=0):
        return timezone.make_aware(datetime(year, month, day, hour, minute), self.tz)

    def _build_appt(self, start, end, profession=None, pk=None):
        appt = Appointment(
            pk=pk,
            professional=self.professional,
            client=self.client_user,
            profession=profession or self.prof_psych,
            start_time=start,
            end_time=end,
        )
        return appt

    def test_valid_single_block_0900_to_0959(self):
        import pytz

        start = self._aware_local(2026, 12, 28, 9, 0)
        end = self._aware_local(2026, 12, 28, 9, 59)
        appt = self._build_appt(start, end)

        appt.clean()
        appt.save()

        self.assertEqual(Appointment.objects.count(), 1)
        self.assertEqual(appt.start_time.tzinfo, pytz.UTC)

    def test_valid_multi_block_0900_to_1159(self):
        start = self._aware_local(2026, 12, 28, 9, 0)
        end = self._aware_local(2026, 12, 28, 11, 59)
        appt = self._build_appt(start, end)

        appt.clean()
        appt.save()

        self.assertEqual(Appointment.objects.filter(pk=appt.pk).count(), 1)
        self.assertEqual(appt.billable_hours(), 3)

    def test_rejects_non_zero_start_minute(self):
        start = self._aware_local(2026, 12, 28, 9, 15)
        end = self._aware_local(2026, 12, 28, 10, 59)
        appt = self._build_appt(start, end)

        with self.assertRaises(ValidationError):
            appt.clean()

    def test_rejects_non_59_end_minute(self):
        start = self._aware_local(2026, 12, 28, 9, 0)
        end = self._aware_local(2026, 12, 28, 10, 30)
        appt = self._build_appt(start, end)

        with self.assertRaises(ValidationError):
            appt.clean()

    def test_rejects_partial_overlap_inside_multi_block(self):
        # Cita existente de 10:00 a 10:59
        existing = self._build_appt(
            self._aware_local(2026, 12, 28, 10, 0),
            self._aware_local(2026, 12, 28, 10, 59),
        )
        existing.clean()
        existing.save()

        # Intento de 09:00 a 11:59 (pisa la de las 10:00)
        overlapping = self._build_appt(
            self._aware_local(2026, 12, 28, 9, 0),
            self._aware_local(2026, 12, 28, 11, 59),
        )

        with self.assertRaises(ValidationError) as ctx:
            overlapping.clean()
        self.assertIn("overlaps", str(ctx.exception))

    def test_allows_adjacent_back_to_back_appointments(self):
        first = self._build_appt(
            self._aware_local(2026, 12, 28, 9, 0),
            self._aware_local(2026, 12, 28, 9, 59),
        )
        first.clean()
        first.save()

        second = self._build_appt(
            self._aware_local(2026, 12, 28, 10, 0),
            self._aware_local(2026, 12, 28, 10, 59),
        )
        second.clean()
        second.save()

        self.assertEqual(Appointment.objects.count(), 2)

    def test_editing_same_appointment_excludes_self_from_overlap(self):
        appt = self._build_appt(
            self._aware_local(2026, 12, 28, 9, 0),
            self._aware_local(2026, 12, 28, 9, 59),
        )
        appt.clean()
        appt.save()

        appt.end_time = self._aware_local(2026, 12, 28, 10, 59)
        appt.clean()
        appt.save()

        self.assertEqual(Appointment.objects.count(), 1)

    def test_rejects_outside_working_hours_and_non_working_day(self):
        outside_hours = self._build_appt(
            self._aware_local(2026, 12, 28, 17, 0),
            self._aware_local(2026, 12, 28, 18, 59),
        )
        with self.assertRaises(ValidationError):
            outside_hours.clean()

        non_working_day = self._build_appt(
            self._aware_local(2026, 12, 29, 9, 0),  # Martes
            self._aware_local(2026, 12, 29, 9, 59),
        )
        with self.assertRaises(ValidationError):
            non_working_day.clean()

    def test_rejects_unassigned_profession(self):
        appt = self._build_appt(
            self._aware_local(2026, 12, 28, 9, 0),
            self._aware_local(2026, 12, 28, 9, 59),
            profession=self.prof_other,
        )
        with self.assertRaises(ValidationError):
            appt.clean()

    def test_rejects_invalid_timezone_string(self):
        self.professional.timezone = "Mars/Olympus_Mons"
        appt = self._build_appt(
            self._aware_local(2026, 12, 28, 9, 0),
            self._aware_local(2026, 12, 28, 9, 59),
        )
        with self.assertRaises(ValidationError):
            appt.clean()

    def test_attach_contiguous_block_counts_stops_at_gap(self):
        slots = [
            {
                "type": "empty",
                "start_time": "09:00AM",
                "professionals": [{"username": "pro_ana"}],
            },
            {
                "type": "empty",
                "start_time": "10:00AM",
                "professionals": [{"username": "pro_ana"}],
            },
            {
                "type": "empty",
                "start_time": "12:00PM",
                "professionals": [{"username": "pro_ana"}],
            },
        ]
        result = attach_contiguous_block_counts(slots, max_blocks=4)

        self.assertEqual(result[0]["professionals"][0]["max_contiguous_blocks"], 2)
        self.assertEqual(result[1]["professionals"][0]["max_contiguous_blocks"], 1)
        self.assertEqual(result[2]["professionals"][0]["max_contiguous_blocks"], 1)
