import json
from zoneinfo import ZoneInfo

from django.test import TestCase
from django.core.exceptions import ValidationError

from .models import Profession, Professional, Appointment, Client, ProfessionalWorkingDay
from .util import get_day_timestamps, get_week, get_week_timestamps, get_appointment_details, \
    get_available_appointments, merge_timestamps

from datetime import datetime, timedelta, timezone, time, date

import pytz


# Create your tests here.


class ProfessionalModelTests(TestCase):
    def setUp(self):
        self.doctor = Profession.objects.create(name="Doctor")
        self.lawyer = Profession.objects.create(name="Lawyer")

        self.juanito = Professional.objects.create(
            first_name="Juanito", last_name="Pérez")
        self.juanito.profession.add(self.doctor, self.lawyer)
        self.juanito.working_days.add("Monday", "Sunday")
        self.juanito.start_working_hours.add(time(9, 0, 0, 000000))
        self.juanito.end_working_hours.add(time(17, 0, 0))

    def test_get_juanito(self):
        juanito = Professional.objects.get(first_name="Juanito")
        first_name = "Juanito"
        last_name = "Pérez"
        self.assertEqual(juanito.first_name, first_name)
        self.assertEqual(juanito.last_name, last_name)

    def test_multiple_professions(self):
        profession = self.juanito.profession.all()

        self.assertEqual(profession.count(), 2)
        self.assertIn(self.doctor, profession)
        self.assertIn(self.lawyer, profession)


class AppointmentModelTests(TestCase):
    def setUp(self):
        self.doctor = Profession.objects.create(name="Doctor")
        self.juanito = Professional.objects.create(
            first_name="Juanito", last_name="Pérez", username="juanito@example.com",
            start_working_hours=time(9, 0, 0, 000000),
            end_working_hours=time(17, 0, 0, 000000),
        )
        self.juanito.profession.add(self.doctor)
        self.client = Client.objects.create(first_name="Fulanito", last_name="De Tal")
        self.start = datetime(2024, 12, 28, 10, tzinfo=pytz.timezone("America/Santiago"))
        self.end = self.start + timedelta(minutes=59)
        self.today = ProfessionalWorkingDay.objects.create(day=datetime.today().strftime("%A"))
        self.juanito.working_days.add(self.today)

    def test_create_appointment(self):
        appointment = Appointment.objects.create(
            client=self.client,
            professional=self.juanito,
            start_time=self.start,
            end_time=self.end,
            profession=self.doctor,
        )

        self.assertEqual(appointment.client, self.client)
        self.assertEqual(appointment.professional, self.juanito)
        self.assertEqual(appointment.start_time, self.start)
        self.assertEqual(appointment.end_time, self.end)
        self.assertEqual(appointment.duration(), 59)

    def test_create_appointments(self):
        def check_appointment(appointment, client, professional):
            self.assertEqual(appointment.client, client)
            self.assertEqual(appointment.professional, professional)
            self.assertEqual(appointment.start_time, self.start)
            self.assertEqual(appointment.end_time, self.end)
            self.assertEqual(appointment.duration(), 59)

        professional1 = Professional.objects.create(
            first_name="John", last_name="Smith", username="john1",
            start_working_hours=time(9, 0, 0, 000000),
            end_working_hours=time(17, 0, 0, 000000),
            timezone=ZoneInfo("America/Santiago"),
        )
        professional1.profession.add(self.doctor)
        professional1.working_days.add(self.today)
        professional2 = Professional.objects.create(
            first_name="John", last_name="Doe", username="john2",
            start_working_hours=time(9, 0, 0, 000000),
            end_working_hours=time(17, 0, 0, 000000),
            timezone=ZoneInfo("America/Santiago"),
        )
        professional2.profession.add(self.doctor)
        professional2.working_days.add(self.today)
        client1 = Client.objects.create(first_name="John", last_name="Doe", username="john3")
        client2 = Client.objects.create(first_name="John", last_name="Doeit", username="john4")
        appointment1 = Appointment.objects.create(
            client=client1,
            professional=professional1,
            start_time=self.start,
            end_time=self.end,
            profession=self.doctor,
        )
        appointment2 = Appointment.objects.create(
            client=client2,
            professional=professional2,
            start_time=self.start,
            end_time=self.end,
            profession=self.doctor,
        )
        check_appointment(appointment1, client1, professional1)
        check_appointment(appointment2, client2, professional2)

    def test_negative_duration(self):
        appointment = Appointment.objects.create(
            client=self.client,
            professional=self.juanito,
            start_time=self.start,
            end_time=self.end - timedelta(hours=2),
            profession=self.doctor,
        )
        with self.assertRaises(ValueError):
            appointment.duration()

    def test_overlapping_appointments(self):
        Appointment.objects.create(
            client=self.client,
            professional=self.juanito,
            start_time=self.start,
            end_time=self.end,
            profession=self.doctor,
        )
        appointment2 = Appointment.objects.create(
            client=self.client,
            professional=self.juanito,
            start_time=self.start + timedelta(hours=0.5),
            end_time=self.end,
            profession=self.doctor,
        )
        with self.assertRaises(ValidationError):
            appointment2.super()


class TimestampsUtilTests(TestCase):
    def setUp(self):
        self.professional_working_days = ProfessionalWorkingDay.objects.create(day="Monday")

        self.doctor = Profession.objects.create(name="Doctor")
        self.lawyer = Profession.objects.create(name="Lawyer")

        self.juanito = Professional.objects.create(
            first_name="Juanito", last_name="Pérez", username="juanito@example.com",
            start_working_hours=time(9, 0, 0, 000000),
            end_working_hours=time(17, 0, 0, 000000),
            timezone="America/Santiago",
        )
        self.juanito.profession.add(self.doctor, self.lawyer)
        self.juanito.working_days.add(1)

        self.client = Client.objects.create(first_name="John", last_name="Doe",
                                            username="john3")

        self.start = datetime(2024, 12, 9, 10)
        self.end = self.start + timedelta(minutes=59)

    def test_one_appointment(self):
        Appointment.objects.create(
            client=self.client,
            professional=self.juanito,
            start_time=self.start.astimezone(pytz.timezone("UTC")),
            end_time=self.end.astimezone(pytz.timezone("UTC")),
            profession=self.doctor
        )
        with open("data.json", "w", encoding="utf-16") as f:
            json.dump(get_day_timestamps(self.juanito.id, date(2024, 12, 9), "test", user_timezone=pytz.timezone("America/Santiago")), f, indent=4, ensure_ascii=False)
        get_day_timestamps(self.juanito.id, date(2024, 12, 9), user_timezone=pytz.timezone("America/Santiago"))


    def test_no_appointments(self):
        get_day_timestamps(self.juanito.id, date(2024, 12, 9), user_timezone=pytz.timezone("America/Santiago"))

    def test_all_appointments(self):
        start = datetime.combine(date(2024, 12, 9), self.juanito.start_working_hours)
        end = start + timedelta(minutes=59)
        for hour in range(8):
            print(hour)
            Appointment.objects.create(
                client=self.client,
                professional=self.juanito,
                start_time=start.astimezone(pytz.timezone("UTC")) + timedelta(hours=hour),
                end_time=end.astimezone(pytz.timezone("UTC")) + timedelta(hours=hour),
                profession=self.doctor
            )
        get_day_timestamps(self.juanito.id, date(2024, 12, 9), user_timezone=pytz.timezone("America/Santiago"))


class GetWeekTests(TestCase):
    def setUp(self):
        self.monday = date(2024, 12, 9)

        self.professional_working_days = ProfessionalWorkingDay.objects.create(day="Monday")

        self.doctor = Profession.objects.create(name="Doctor")
        self.lawyer = Profession.objects.create(name="Lawyer")

        self.juanito = Professional.objects.create(
            first_name="Juanito", last_name="Pérez", username="juanito@example.com",
            start_working_hours=time(9, 0, 0, 000000),
            end_working_hours=time(17, 0, 0, 000000),
        )
        self.juanito.profession.add(self.doctor, self.lawyer)
        self.juanito.working_days.add(1)

        self.client = Client.objects.create(first_name="John", last_name="Doe",
                                            username="john3")

    def test_get_week(self):
        result = ["2024, "]
        for day in range(7):
            today = (self.monday + timedelta(days=day))
            get_week(day=today)
            day += 1
            # self.assertEqual(result, get_week(today=today))

    def test_get_week_appointments(self):
        print(get_week_timestamps(self.juanito.id, day=self.monday, user_timezone=pytz.timezone("America/Santiago")))


class GetAppointmentDetailsTests(TestCase):
    def setUp(self):
        days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        for day in days:
            ProfessionalWorkingDay.objects.get_or_create(day=day)

        self.doctor = Profession.objects.create(name="Doctor")
        self.lawyer = Profession.objects.create(name="Lawyer")

        self.wednesday = ProfessionalWorkingDay.objects.get(day="Wednesday")
        self.today = ProfessionalWorkingDay.objects.get(day=datetime.today().strftime("%A"))

        self.juanito = Professional.objects.create(
            first_name="Juanito", last_name="Pérez", username="juanito@example.com",
            start_working_hours=time(9, 0, 0, 000000),
            end_working_hours=time(19, 0, 0, 000000),
            timezone="America/Santiago",
        )

        self.fulanito = Professional.objects.create(
            first_name="Fulanito", last_name="De tal", username="fulanito@example.com",
            start_working_hours=time(9, 0, 0, 000000),
            end_working_hours=time(19, 0, 0, 000000),
            timezone="America/Santiago",
        )

        self.juanito.profession.add(self.doctor, self.lawyer)
        self.juanito.working_days.add(self.today)

        self.fulanito.profession.add(self.doctor, self.lawyer)
        self.fulanito.working_days.add(self.today)

        self.juanito.super()
        self.fulanito.super()

        self.client = Client.objects.create(first_name="John", last_name="Doe",
                                            username="john3")

        self.start = pytz.timezone("America/Santiago").localize(datetime(2024, 12, 30, 13))
        self.end = self.start + timedelta(minutes=59)

        self.appointment = Appointment.objects.create(
            client=self.client,
            professional=self.juanito,
            start_time=self.start,
            end_time=self.end,
            profession=self.doctor
        )

        self.appointment2 = Appointment.objects.create(
            client=self.client,
            professional=self.fulanito,
            start_time=self.start + timedelta(hours=5),
            end_time=self.end + timedelta(hours=5),
            profession=self.doctor
        )

        self.appointment.super()
        self.appointment2.super()

    def test_get_appointment_details(self):
        print("Initializing test: get_appointment_details()")
        print(get_appointment_details(self.appointment.id, pytz.timezone("America/Santiago")))

    def test_get_professionals_by_profession(self):
        data = get_available_appointments(self.doctor, datetime.now(tz=pytz.timezone("America/Santiago")).date(),
                                   user_timezone=pytz.timezone("America/Santiago"))

        with open("data.json", "w", encoding="utf-16") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)


class MergeTimestampsTests(TestCase):
    def setUp(self):
        with open("data.json", encoding="utf-16") as f:
            self.json = json.load(f)

    def test_merge_timestamps(self):
        timestamps = self.json.get("timestamps")
        merged = []
        for timestamp in timestamps:
            print(timestamp)
            merged = merge_timestamps(timestamps, [timestamp])

        with open("data1.json", "w", encoding="utf-16") as f:
            json.dump(merged, f, indent=4, ensure_ascii=False)



class EmptyWorkingDaysTests(TestCase):
    def setUp(self):
        days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        for day in days:
            if not datetime.today().strftime("%A") == day:
                ProfessionalWorkingDay.objects.get_or_create(day=day)

        date_today = datetime.today().strftime("%A")
        self.today = ProfessionalWorkingDay.objects.create(day=date_today)

        self.doctor = Profession.objects.create(name="Doctor")

        self.juanito = Professional.objects.create(
            first_name="Juanito", last_name="Pérez", username="juanito@example.com",
            start_working_hours=time(9, 0, 0, 000000),
            end_working_hours=time(19, 0, 0, 000000),
            timezone="America/Santiago",
        )

        self.fulanito = Professional.objects.create(
            first_name="Fulanito", last_name="De tal", username="fulanito@example.com",
            start_working_hours=time(9, 0, 0, 000000),
            end_working_hours=time(19, 0, 0, 000000),
            timezone="America/Santiago",
        )

        self.juanito.profession.add(self.doctor)
        self.juanito.working_days.add(self.today)
        self.juanito.super()

        self.fulanito.profession.add(self.doctor)
        self.fulanito.working_days.add(self.today)
        self.fulanito.super()

        self.client = Client.objects.create(first_name="John", last_name="Doe",
                                            username="john3")

        self.start = pytz.timezone("America/Santiago").localize(datetime(2024, 12, 29, 13))
        self.end = self.start + timedelta(minutes=59)

        self.appointment = Appointment.objects.create(
            client=self.client,
            professional=self.juanito,
            start_time=self.start,
            end_time=self.end,
            profession=self.doctor
        )

        self.appointment2 = Appointment.objects.create(
            client=self.client,
            professional=self.fulanito,
            start_time=self.start,
            end_time=self.end,
            profession=self.doctor
        )

        self.appointment.super()
        self.appointment2.super()

    def test_empty_working_days(self):
        week = get_week()

        data = {
            "timezone": "America/Santiago",
            "profession": "Doctor",
            "previous_week": (datetime.now(tz=pytz.timezone("America/Santiago")) - timedelta(days=7)).strftime('%Y%m%d'),
            "next_week": (datetime.now(tz=pytz.timezone("America/Santiago")) + timedelta(days=7)).strftime('%Y%m%d'),
          # "week":
        }
        week_timestamps = []
        valid_timestamps = []
        empty = []

        professionals = [self.juanito, self.fulanito]

        for day in week:
            day_template = {
                "date": day.strftime('%A, %B %d'),
                # "timestamps":
            }

            for professional in professionals:
                if professional.working_days.filter(day=day.strftime("%A")).exists():
                    day_timestamps = get_day_timestamps(professional.id, day, pytz.timezone("America/Santiago"),
                                       "schedule")
                    valid_timestamps.append(dict(professional = professional, timestamps = day_timestamps))


            for valid_timestamp in valid_timestamps:
                empty = merge_timestamps(empty, valid_timestamp.get("timestamps").get("timestamps"))

            if empty:
                day_template["timestamps"] = empty
            else:
                day_template["timestamps"] = [dict(message="No professionals available")]

            week_timestamps.append(day_template)

        data["week"] = week_timestamps

        with open("data1.json", "w", encoding="utf-16") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
