import calendar
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytz
from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.utils import timezone

from .models import (
    Appointment,
    Client,
    Profession,
    Professional,
    ProfessionalWorkingDay,
)

"""
    Appointments and Schedule API
    - Vicente Mancilla 2024/25
"""


def get_day_timestamps(
    user_id: Professional.pk, date: datetime.date, user_timezone=None, *args
):
    """
    This method takes four arguments: User ID, the day you want to query using the Django ORM,
    the user's timezone for convertion and one last optional argument: schedule.
    """
    if not user_timezone:
        raise UnboundLocalError("You must specify a timezone")

    try:
        professional = Professional.objects.get(pk=user_id)
    except Professional.DoesNotExist:
        raise ValueError("This professional does not exist.")

    tz = ZoneInfo(user_timezone) if isinstance(user_timezone, str) else user_timezone

    start_working_hours = datetime.combine(
        date, professional.start_working_hours, tzinfo=ZoneInfo(professional.timezone)
    )
    end_working_hours = datetime.combine(
        date, professional.end_working_hours, tzinfo=ZoneInfo(professional.timezone)
    )

    start_working_hours = start_working_hours.astimezone(pytz.UTC).astimezone(tz)
    end_working_hours = end_working_hours.astimezone(pytz.UTC).astimezone(tz)
    delta = end_working_hours - start_working_hours

    appointments = list(
        Appointment.objects.select_related(
            "client", "professional", "profession"
        ).filter(
            professional=professional,
            start_time__lt=end_working_hours,
            end_time__gt=start_working_hours,
        )
    )

    data = {
        "day": date.strftime("%A, %B %d, %Y"),
        "timezone": f"{user_timezone}",
    }

    pro_dict = {
        "username": professional.username,
        "name": f"{professional.first_name} {professional.last_name}".strip(),
        "price_per_hour": professional.price_per_hour,
    }

    if "schedule" in args:
        data["professionals"] = [pro_dict]

    if "test" in args:
        data["professional"] = (
            f"{professional.first_name} {professional.last_name}, "
            f"{professional.start_working_hours.strftime('%I:%M%p')} - "
            f"{professional.end_working_hours.strftime('%I:%M%p')}"
        )

    timestamps = []
    cutoff_utc = timezone.now().astimezone(pytz.UTC) + timedelta(minutes=30)

    try:
        if professional.working_days.get(day=date.strftime("%A")):
            total_hours = int(delta.total_seconds() // 3600)
            for hour in range(total_hours):
                slot_start = start_working_hours + timedelta(hours=hour)
                slot_end = slot_start + timedelta(minutes=59)

                slot_start_utc = slot_start.astimezone(pytz.UTC)
                slot_end_utc = (slot_start + timedelta(hours=1)).astimezone(pytz.UTC)

                coinciding_appointment = next(
                    (
                        appt
                        for appt in appointments
                        if appt.start_time.astimezone(pytz.UTC) < slot_end_utc
                        and appt.end_time.astimezone(pytz.UTC) > slot_start_utc
                    ),
                    None,
                )

                if coinciding_appointment:
                    block_details = {
                        "type": "appointment",
                        "id": coinciding_appointment.id,
                        "start_time": coinciding_appointment.start_time.astimezone(
                            tz
                        ).strftime("%I:%M%p"),
                        "end_time": coinciding_appointment.end_time.astimezone(
                            tz
                        ).strftime("%I:%M%p"),
                        "duration": f"{int(coinciding_appointment.duration())} minutes",
                        "profession": coinciding_appointment.profession.name,
                        "professional": (
                            f"{coinciding_appointment.professional.first_name} "
                            f"{coinciding_appointment.professional.last_name}"
                        ),
                        "client": (
                            f"{coinciding_appointment.client.first_name} "
                            f"{coinciding_appointment.client.last_name}"
                        ),
                    }
                else:
                    if "schedule" in args and slot_start_utc < cutoff_utc:
                        continue

                    block_details = {
                        "type": "empty",
                        "start_time": slot_start.strftime("%I:%M%p"),
                        "end_time": slot_end.strftime("%I:%M%p"),
                        "duration": "59 minutes",
                        "timezone": f"{user_timezone}",
                    }

                    if "schedule" in args:
                        block_details["professionals"] = [dict(pro_dict)]
                    else:
                        block_details["professional"] = (
                            f"{professional.first_name} {professional.last_name}".strip()
                        )

                if not ("schedule" in args and block_details["type"] == "appointment"):
                    timestamps.append(block_details)

            data["timestamps"] = timestamps

    except ProfessionalWorkingDay.DoesNotExist:
        data["message"] = "This professional does not work in that day."

    return data


def get_week(day=None):
    """
    Using timezone.now() or any given day, this function returns a list of the days of the week.

    :param day: datetime.date
    :return: A list of datetime.date objects from Monday to Sunday.
    """

    if not day:
        day = timezone.now().date()

    offset_days = calendar.MONDAY + day.weekday()
    monday = day - timedelta(days=offset_days)

    result = []

    for day in range(7):
        result.append(monday + timedelta(days=day))

    return result


def get_week_timestamps(user_id, day, user_timezone):
    """
    Using the previously written functions, get_day_timestamps() and get_week(),
    this function returns a dictionary containing the previous and next week dates for querying,
    and the daily timestamps for each day in the week on a way that can be JSON-ified.

    :param user_id: The identifier of the professional for which the schedule should be generated.
    :param day: A specific date input that determines the target week for generating the schedule.
    :param user_timezone: The user's timezone as a pytz.timezone object, used for converting timestamps to the professional's timezone.

    :return: A list of daily timestamps for each day in the week, adjusted based on the user's timezone,
    a day that is a week behind, and a week that is a week ahead for the previous and next week buttons, respectively.
    """
    week = get_week(day)

    data = {
        "previous_week": (day - timedelta(days=7)).strftime("%Y-%m-%d"),
        "next_week": (day + timedelta(days=7)).strftime("%Y-%m-%d"),
        # "schedule": schedule_list
    }

    schedule_list = []
    for days in week:
        day_schedule = get_day_timestamps(user_id, days, user_timezone)
        schedule_list.append(day_schedule)

    data["schedule"] = schedule_list
    return data


def get_appointment_details(appointment_id, user_timezone=None):
    """
    Using the appointment ID, this function returns a dictionary containing the appointment details.

    :param appointment_id: The ID of the appointment to be queried.
    :param user_timezone: The user's timezone as a pytz.timezone object,
    used for converting timestamps to the professional's timezone.

    :return: A dict containing the appointments details for the front-end to read.
    """
    try:
        appointment = Appointment.objects.get(pk=appointment_id)
    except Appointment.DoesNotExist:
        raise ValueError("This appointment does not exist.")

    if not user_timezone:
        raise UnboundLocalError("You must specify a timezone.")

    data = {
        "timezone": f"{user_timezone}",
        "client": f"{appointment.client.first_name} {appointment.client.last_name}",
        "professional": f"{appointment.professional.first_name} {appointment.professional.last_name}",
        "date": f"{appointment.start_time.astimezone(user_timezone).strftime('%a, %B %d')}",
        "start_time": appointment.start_time.astimezone(user_timezone).strftime(
            "%I:%M%p"
        ),
        "end_time": appointment.end_time.astimezone(user_timezone).strftime("%I:%M%p"),
        "profession": appointment.profession.name,
        "price": appointment.professional.price_per_hour,
        "paid": appointment.paid,
    }

    return data


def merge_timestamps(timestamps1, timestamps2):
    """
    Merge two lists of timestamp dictionaries, combining their data and maintaining formatting.

    Consolidates overlapping entries of the same (type, start_time). For non-appointment
    entries, merges and deduplicates associated professionals by username while preserving
    dict objects (with fallback support for legacy [label, username] pairs).
    """

    def parse_time(time_str):
        return datetime.strptime(time_str, "%I:%M%p")

    def normalize_professionals(prof_list):
        by_key = {}
        for prof in prof_list or []:
            if isinstance(prof, dict):
                key = (
                    prof.get("username")
                    or f"{prof.get('name', '')}|{prof.get('price_per_hour', '')}"
                )
                by_key[key] = prof
            elif isinstance(prof, (list, tuple)) and len(prof) >= 2:
                label, username = prof[0], prof[1]
                by_key[username] = {
                    "username": username,
                    "name": str(label),
                    "price_per_hour": None,
                }
            else:
                key = str(prof)
                by_key[key] = {"username": key, "name": key, "price_per_hour": None}
        return list(by_key.values())

    merged = {}
    for item in timestamps1 or []:
        key = (item["type"], item["start_time"])
        entry = dict(item)
        if entry.get("type") != "appointment":
            entry["professionals"] = normalize_professionals(entry.get("professionals"))
        merged[key] = entry

    for item2 in timestamps2 or []:
        key = (item2["type"], item2["start_time"])
        entry2 = dict(item2)
        if entry2.get("type") != "appointment":
            entry2["professionals"] = normalize_professionals(
                entry2.get("professionals")
            )

        if key in merged and entry2.get("type") != "appointment":
            combined = (merged[key].get("professionals") or []) + (
                entry2.get("professionals") or []
            )
            merged[key]["professionals"] = normalize_professionals(combined)
        else:
            merged[key] = entry2

    merged_list = list(merged.values())
    merged_list.sort(key=lambda x: parse_time(x["start_time"]))
    return merged_list


def get_available_appointments(profession, day, user_timezone):
    """
    Retrieves available appointment timestamps for a specific profession on a given day
    and timezone. The function identifies professionals available within the provided
    profession, calls get_day_timestamps() for each professional with a special argument
    in order to get their available timestamps, and returns a dictionary containing
    all the data needed for the front-end to render the schedule and to create an appointment.

    :param profession: Name of the profession to search professionals for.
    :param day: The specific date to retrieve appointments for.
    :param user_timezone: The timezone of the user requesting the appointment details. Defaults to None.

    :return: A dictionary containing information about the day, user timezone,
        profession, previous week's date, next week's date, and available
        timestamps. If no professionals are available, the function will also return a message indicating no availability.

    :raises ValidationError: If no professionals are available for the requested profession.
    :raises ObjectDoesNotExist: If the provided profession does not exist.
    """
    try:
        profession = Profession.objects.get(name=profession)

    except Profession.DoesNotExist:
        raise ValidationError("This profession does not exist.")

    professionals = Professional.objects.filter(profession=profession)
    if not professionals.exists():
        raise ValidationError("This profession does not have any professionals.")

    data = {
        "date": day.strftime("%A, %B %d, %Y"),
        "timezone": f"{user_timezone}",
        "profession": f"{profession.name}",
        "previous_week": (day - timedelta(days=7)).strftime("%Y%m%d"),
        "next_week": (day + timedelta(days=7)).strftime("%Y%m%d"),
        # "week":
    }

    valid_timestamps = []
    empty = []

    for professional in professionals:
        if professional.working_days.filter(day=day.strftime("%A")).exists():
            day_timestamps = get_day_timestamps(
                professional.id, day, user_timezone, "schedule"
            )
            valid_timestamps.append(
                dict(
                    professional=professional,
                    timestamps=day_timestamps,
                    email=professional.email,
                )
            )

    for valid_timestamp in valid_timestamps:
        empty = merge_timestamps(
            empty, valid_timestamp.get("timestamps").get("timestamps")
        )

    if empty:
        data["slots"] = attach_contiguous_block_counts(empty)
    else:
        data["slots"] = [dict(message="No professionals available")]

    return data


def get_current_and_past_appointments(client_id, user_timezone):
    """
    Retrieve and structure data of current and past appointments for a given client.

    Using Django's ORM, this function fetches the current and past appointments of a specific client,
    filtering based on whether the appointment occurs in the future or past relative
    to the current time. It structures these appointments into a dictionary
    format, returning detailed information about each appointment for a better
    display of records.

    :param client_id: Unique identifier for the client whose appointments are going
            to be fetched.
    :param user_timezone: The timezone of the user to localize
            appointment start and end times.

    Raises:
        ValidationError: If the provided client_id does not correspond to an
            existing client.

    Returns:
        dict: A dictionary with two keys, "current" and "past", representing lists
            of the client's current and past appointment details, respectively,
            including metadata about professionals, prices, and times.
    """

    try:
        client = Client.objects.get(pk=client_id)
    except Client.DoesNotExist:
        raise ValidationError("This client does not exist.")

    current_appointments = Appointment.objects.filter(
        client=client, start_time__gte=timezone.now()
    ).order_by("start_time")
    past_appointments = Appointment.objects.filter(
        client=client, start_time__lt=timezone.now()
    ).order_by("-start_time")

    current_appointments_list = []
    past_appointments_list = []

    for appointment in current_appointments:
        current_appointments_list.append(
            {
                "id": appointment.id,
                "professional": f"{appointment.professional.first_name} {appointment.professional.last_name}",
                "profession": appointment.profession.name,
                "start_time": timezone.localtime(
                    appointment.start_time, user_timezone
                ).strftime("%I:%M %p"),
                "end_time": timezone.localtime(
                    appointment.end_time, user_timezone
                ).strftime("%I:%M %p"),
                "date": timezone.localtime(
                    appointment.start_time, user_timezone
                ).strftime("%a, %B %d, %I:%M %p"),
                "paid": appointment.paid,
                "price": appointment.professional.price_per_hour,
            }
        )

    for appointment in past_appointments:
        past_appointments_list.append(
            {
                "id": appointment.id,
                "professional": f"{appointment.professional.first_name} {appointment.professional.last_name}",
                "profession": appointment.profession.name,
                "start_time": timezone.localtime(
                    appointment.start_time, user_timezone
                ).strftime("%I:%M %p"),
                "end_time": timezone.localtime(
                    appointment.end_time, user_timezone
                ).strftime("%I:%M %p"),
                "date": timezone.localtime(
                    appointment.start_time, user_timezone
                ).strftime("%A, %B %d, %Y"),
                "price": appointment.professional.price_per_hour,
            }
        )

    data = {"current": current_appointments_list, "past": past_appointments_list}

    return data


def attach_contiguous_block_counts(slots, max_blocks: int = 4):
    """
    Para cada slot 'empty', agrega en cada profesional su `max_contiguous_blocks`
    (cuantos bloques consecutivos de 59 min tiene libres desde ese start_time).
    """
    if not slots:
        return slots

    parsed_starts = [datetime.strptime(s["start_time"], "%I:%M%p") for s in slots]

    for i, slot in enumerate(slots):
        if slot.get("type") != "empty":
            continue

        for prof in slot.get("professionals", []):
            username = prof.get("username")
            if not username:
                continue

            count = 0
            expected_prev = None
            for j in range(i, len(slots)):
                if count >= max_blocks:
                    break
                candidate = slots[j]
                if candidate.get("type") != "empty":
                    break

                current_start = parsed_starts[j]
                if expected_prev is not None and (
                    current_start - expected_prev
                ) != timedelta(hours=1):
                    break

                has_prof = any(
                    p.get("username") == username
                    for p in candidate.get("professionals", [])
                )
                if not has_prof:
                    break

                count += 1
                expected_prev = current_start

            prof["max_contiguous_blocks"] = count

    return slots
