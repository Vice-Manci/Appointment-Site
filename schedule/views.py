from datetime import datetime
from json import loads
import logging
from zoneinfo import ZoneInfo

import pytz
import stripe

from concurrent.futures import ThreadPoolExecutor
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.http import HttpRequest, JsonResponse, HttpResponse
from django.shortcuts import render, redirect
from django.urls.exceptions import NoReverseMatch
from django.utils import timezone
from django.utils.datastructures import MultiValueDictKeyError
from django.views.decorators.csrf import csrf_exempt

from .backends import ClientBackend, ProfessionalBackend
from .models import Client, Profession, Professional, Appointment, ProfessionalWorkingDay
from .util import get_week_timestamps, get_appointment_details, get_available_appointments, \
    get_current_and_past_appointments


# Helper functions
def get_timezone(request: HttpRequest):
    tzname: str | None = request.COOKIES.get('django_timezone')
    if tzname:
        user_timezone = pytz.timezone(tzname)
    else:
        # Default to UTC if timezone is not set
        user_timezone = pytz.timezone(settings.TIME_ZONE)

    return user_timezone

_mail_executor = ThreadPoolExecutor(max_workers=2)
logger = logging.getLogger(__name__)

def _send_confirmation_email(appointment_id: int, client_tz) -> None:
    from django.db import connections
    from schedule.models import Appointment

    try:
        appointment = Appointment.objects.select_related(
            "client", "professional", "profession"
        ).get(pk=appointment_id)

        client_dt = appointment.start_time.astimezone(client_tz)
        pro_tz = (
            ZoneInfo(appointment.professional.timezone)
            if isinstance(appointment.professional.timezone, str)
            else appointment.professional.timezone
        )
        pro_dt = appointment.start_time.astimezone(pro_tz)

        try:
            send_mail(
                subject="Appointment created - Scheduling System",
                message=(
                    f"Your {client_dt.strftime('%a, %B %d at %H:%M')} {client_tz} "
                    f"{appointment.profession} appointment has been created."
                ),
                from_email=settings.EMAIL_HOST_USER,
                recipient_list=[appointment.client.email],
                fail_silently=False,
            )
        except Exception:
            logger.exception("Failed sending confirmation email to client for appointment %s", appointment_id)

        try:
            send_mail(
                subject="Appointment created - Scheduling System",
                message=(
                    f"{appointment.client.get_full_name()} created a "
                    f"{pro_dt.strftime('%a, %B %d at %H:%M')} {appointment.professional.timezone} "
                    f"{appointment.profession} appointment with you."
                ),
                from_email=settings.EMAIL_HOST_USER,
                recipient_list=[appointment.professional.email],
                fail_silently=False,
            )
        except Exception:
            logger.exception("Failed sending confirmation email to professional for appointment %s", appointment_id)
    finally:
        connections.close_all()


def queue_confirmation_email(appointment_id: int, client_tz) -> None:
    transaction.on_commit(
        lambda: _mail_executor.submit(_send_confirmation_email, appointment_id, client_tz)
    )

# Create your views here.
def index(request: HttpRequest):
    return render(request, "capstone/index.html")


@transaction.atomic
def register(request):
    # Fetch available professions and workdays for the registration process
    args = {
        "professions": Profession.objects.all(),
        "work_days": ProfessionalWorkingDay.objects.all(),
    }

    if request.method == "POST":
        # General fields
        first_name = request.POST["first_name"]
        last_name = request.POST["last_name"]
        email = request.POST["email"]
        role = request.POST["role"]
        password = request.POST["password"]
        confirmation = request.POST["confirmation"]

        # Autosave the form
        args["form_data"] = request.POST

        # Password confirmations (if it coincides and length)
        if password != confirmation:
            messages.warning(request, "Passwords must match!")
            return render(request, "register.html", args)
        elif len(password) < 6:
            messages.warning(
                request, "Password must be at least 6 characters long.")
            return render(request, "register.html", args)

        # Email specific confirmations
        if (Client.objects.filter(email=email).exists()
                or Professional.objects.filter(email=email).exists()):
            messages.warning(request, "Email already registered.")
            return render(request, "register.html", args)

        # Professional specific fields
        if role == "Professional":
            professions = request.POST.getlist("professions")
            work_days = request.POST.getlist("work_days")
            professional_timezone = get_timezone(request)
            price = request.POST["price"]

            if (len(professions) <= 0 or len(work_days) <= 0):
                messages.warning(
                    request, "Enter at least one profession or one work day.")
                return render(request, "register.html", args)

            # Fetch start and end work hours and convert them to UTC
            try:
                start_working_hours = timezone.make_aware(
                    datetime.strptime(request.POST.get(
                        "start_hour", False), "%H:%M").time(),
                    timezone=professional_timezone
                )
                end_working_hours = timezone.make_aware(
                    datetime.strptime(request.POST.get(
                        "end_hour", False), "%H:%M").time(),
                    timezone=professional_timezone
                )

            except (TypeError, ValueError, NoReverseMatch):
                messages.warning(request, "Please enter a valid time.")
                return render(request, "register.html", args)

        # Autosave the form again
        args["form_data"] = request.POST

        # Try to create the user, and send a confirmation email
        try:
            with transaction.atomic():
                if role == "Client":
                    user = Client.objects.create_user(
                        username=email, email=email, password=password,
                        first_name=first_name, last_name=last_name
                    )
                    user.super()
                elif role == "Professional":
                    user = Professional.objects.create_user(
                        username=email, email=email, password=password,
                        first_name=first_name, last_name=last_name,
                        start_working_hours=start_working_hours, end_working_hours=end_working_hours,
                        timezone=professional_timezone, price_per_hour=price,
                    )
                    for profession in professions:
                        user.profession.add(
                            Profession.objects.get(name=profession))

                    for work_day in work_days:
                        user.working_days.add(
                            ProfessionalWorkingDay.objects.get(day=work_day))

                    user.super()
            login(request, user, backend=f"schedule.backends.{role}Backend")
            send_mail("Scheduling System register",
                      f"Hi, {first_name},\nYou have successfully registered into the Scheduling System!",
                      settings.EMAIL_HOST_USER,
                      [email])
            messages.success(request, "Registered Successfully!")
            return redirect("index")

        # Handles model exceptions
        except ValidationError as e:
            if "hours" in str(e):
                messages.warning(
                    request, "Start hour must be before than end hour.")
            elif "name" in str(e):
                messages.warning(request, "Please enter a name.")
            else:
                print(e)
                messages.warning(request, f"Unhandled error: {str(e)}")

            return render(request, "register.html", args)

        # Handles some cryptic SQLite errors that just say that the email has been registered previously
        except (IntegrityError, UnboundLocalError) as e:
            if "UNIQUE constraint failed:" in str(e):
                messages.warning(
                    request, "That email has been registered previously.")
            else:
                print(e)
                messages.warning(
                    request, f"An unknown error has appeared: {str(e)}")
            return render(request, "register.html", args)

        except MultiValueDictKeyError:
            messages.warning(request, "Please enter your role.")
            return render(request, "register.html", args)
    return render(request, "register.html", args)


def login_view(request):
    if request.method == "POST":
        email = request.POST["username"]
        password = request.POST["password"]
        try:
            role = request.POST["role"]
            if role == "Client" and Client.objects.filter(email=email).exists():
                user = ClientBackend.authenticate(
                    request, email=email, password=password)
            elif role == "Professional" and Professional.objects.filter(email=email).exists():
                user = ProfessionalBackend.authenticate(
                    request, email=email, password=password)
            else:
                messages.warning(request, "Invalid email.")
                return redirect("login")
        except MultiValueDictKeyError:
            messages.warning(request, "Please enter your role.")
            return redirect("login")

        if user:
            login(request, user, backend=f"schedule.backends.{role}Backend")

            return redirect("index")
        else:
            messages.warning(request, "Invalid username or password.")
            return redirect("login")
    else:
        return render(request, "login.html")


def logout_view(request):
    logout(request)
    messages.success(request, "Logged out.")
    return redirect("index")


def services(request):
    professions = []
    try:
        professions = Profession.objects.all()
    except Profession.DoesNotExist:
        messages.warning(request, "There are no professions yet.")
    except Professional.DoesNotExist:
        pass

    args = {
        "professions": professions,
    }
    return render(request, "capstone/services.html", args)


def professions(request, id):
    try:
        professionals = Professional.objects.filter(profession=id)
        profession = Profession.objects.get(pk=id).name
    except Profession.DoesNotExist:
        profession = ""
        messages.warning(request, "This profession doesn't exist.")
    except Professional.DoesNotExist:
        messages.warning(
            request, f"There are no {Profession.objects.get(pk=id).name}s yet.")

    args = {
        "professionals": professionals,
        "profession": profession
    }
    return render(request, "capstone/services.html", args)


def professional(request, id):
    try:
        professional = Professional.objects.get(pk=id)
        professions = Profession.objects.filter(professional=professional)
    except Professional.DoesNotExist:
        professional = ""
        messages.warning(
            request, f"The solicited professional does not exist.")
    except Profession.DoesNotExist:
        professions = ""
        messages.warning(
            request, f"This professional does not have a profession.")

    args = {
        "professional": professional,
        "professions": professions,
    }
    return render(request, "capstone/professional.html", args)


@login_required
def schedule_appointment(request):
    professions = Profession.objects.all()

    if Professional.objects.filter(username=request.user.username).exists():
        messages.warning(
            request, "You are not authorized to create an appointment.")
        return redirect("account")

    args = {
        "professions": professions,
        "today": timezone.now().strftime("%Y-%m-%d"),
    }
    return render(request, "capstone/schedule.html", args)


@login_required
def render_schedule(request):
    if request.method == "POST":
        try:
            data = loads(request.body)
            date = data["date"]
            profession = data["profession"]
            profession = Profession.objects.get(name=profession)
        except MultiValueDictKeyError:
            messages.warning(request, "Please select a profession.")
            return redirect("schedule")
        except Profession.DoesNotExist:
            messages.warning(request, "Please select a profession.")
            return HttpResponse(status=418)

        date = datetime.strptime(str(date), "%Y-%m-%d")
        return JsonResponse(get_available_appointments(profession, date, user_timezone=get_timezone(request)), safe=False)


@login_required
@transaction.atomic
def create_appointment(request):
    client_timezone = get_timezone(request)
    if request.method == "POST":
        data = loads(request.body)
        date = data["date"]
        profession = data["profession"]
        professional = data["professional"]

        start_time = datetime.strptime(
            f"{date}, {data['startTime']}", '%A, %B %d, %Y, %I:%M%p')
        end_time = datetime.strptime(
            f"{date}, {data['endTime']}", '%A, %B %d, %Y, %I:%M%p')

        start_time = client_timezone.localize(start_time)
        end_time = client_timezone.localize(end_time)

        try:
            client = request.user.username
            with transaction.atomic():
                client = Client.objects.get(username=client)
                professional = Professional.objects.get(username=professional)

                appointment = Appointment.objects.create(
                    professional=professional, client=client,
                    start_time=start_time, end_time=end_time,
                    profession=Profession.objects.get(name=profession))
                appointment.super()

                queue_confirmation_email(appointment_id=appointment.pk, client_tz=client_timezone)

                messages.success(request, "Appointment created successfully.")
                return HttpResponse(status=200)
        except Client.DoesNotExist:
            messages.warning(
                request, "You are not authorized to create an appointment.")
            return redirect("schedule")
        except Professional.DoesNotExist:
            messages.warning(
                request, "We are sorry but the solicited professional does not exist anymore.")
            return redirect("schedule")
        except ValidationError as e:
            if "overlaps" in str(e):
                messages.warning(
                    request, "We are sorry, but the selected time is already booked.")
                return redirect("schedule")
            else:
                print(e)
                messages.warning(request, str(e))
                return redirect("schedule")


@login_required
def my_appointments(request, date):
    date = datetime.strptime(str(date), "%Y-%m-%d").date()

    return JsonResponse(get_week_timestamps(request.user.id, date, user_timezone=get_timezone(request)), safe=False)


@login_required
def appointment_details(request, appointment_id):
    try:
        appointment = Appointment.objects.get(pk=appointment_id)
    except Appointment.DoesNotExist:
        messages.warning(request, "This appointment doesn't exist.")
        return JsonResponse({"message": True}, status=404)

    if request.method == "POST":
        data = loads(request.body)
        action = data.get("action")

        if action == "DELETE":
            send_mail("Appointment cancelled - Scheduling System",
                      f"Your {appointment.start_time.astimezone(get_timezone(request)).strftime('%a, %B %d at %H:%M')} appointment has been cancelled.",
                      settings.EMAIL_HOST_USER, [appointment.client.email, appointment.professional.email])
            appointment.delete()
            return HttpResponse(status=200)

    # Ensures that only the professional or client can see or delete the appointment
    if (Professional.objects.filter(username=request.user.username).exists()
            or Client.objects.filter(username=request.user.username).exists()):
        return JsonResponse(get_appointment_details(appointment_id, user_timezone=get_timezone(request)), safe=False, status=200)

    else:
        messages.warning(
            request, "You are not authorized to view this appointment.")
        return JsonResponse({"message": True}, status=404)


@login_required
def display_appointment_details(request, appointment_id):
    return render(request, "capstone/appointment_details.html", {"appointment_id": appointment_id})


@login_required
def account(request):
    if Professional.objects.filter(username=request.user.username).exists():
        args = {
            "professional": True,
        }
    else:
        appointments = get_current_and_past_appointments(
            request.user.id, user_timezone=get_timezone(request))

        args = {
            "professional": False,
            "past_appointments": appointments["past"],
            "current_appointments": appointments["current"],
            "timezone": get_timezone(request),
        }
    return render(request, "capstone/account.html", args)


# Stripe related views
stripe.api_key = settings.STRIPE_SECRET_KEY
endpoint_secret = settings.STRIPE_WEBHOOK_SECRET


def create_checkout_session(request, appointment_id):
    appointment = Appointment.objects.get(pk=appointment_id)
    professional = appointment.professional
    checkout_session = stripe.checkout.Session.create(
        line_items=[
            {
                'price_data': {
                    'currency': 'usd',
                    'product_data': {
                        'name': f'{appointment.profession} appointment with {professional.first_name} {professional.last_name}',
                    },
                    # Multiply by a hundred because Stripe expects the price in cents.
                    'unit_amount': int(professional.price_per_hour * 100),
                },
                'quantity': 1,
            },
        ],
        metadata={
            'appointment': appointment_id,
        },
        mode='payment',
        # I don't really know how to un-hardcode the URLs below
        success_url=f"http://{request.get_host()}/success/{appointment_id}",
        cancel_url=f"http://{request.get_host()}/cancel/{appointment_id}",
    )
    return redirect(checkout_session.url, code=303)


# Absolutely not violating the DRY principle at all
def payment_cancelled(request, appointment_id):
    try:
        appointment = Appointment.objects.get(pk=appointment_id)
    except Appointment.DoesNotExist:
        messages.warning(request, "This appointment doesn't exist.")
        return redirect("schedule")

    args = {
        "appointment": appointment,
    }
    return render(request, "capstone/Stripe Templates/cancel.html", args)


def payment_success(request, appointment_id):
    try:
        appointment = Appointment.objects.get(pk=appointment_id)
    except Appointment.DoesNotExist:
        messages.warning(request, "This appointment doesn't exist.")
        return redirect("schedule")

    args = {
        "appointment": appointment,
    }
    return render(request, "capstone/Stripe Templates/success.html", args)


def fulfill_checkout(request, session_id):
    # Retrieve the Checkout Session from the API with line_items expanded
    checkout_session = stripe.checkout.Session.retrieve(
        session_id, expand=['line_items'],
    )

    @transaction.atomic
    def fulfill_order():
        appointment = Appointment.objects.select_for_update().get(
            pk=loads(str(checkout_session))["metadata"]["appointment"])
        if appointment.paid:
            return appointment

        if checkout_session.payment_status != 'unpaid':
            with transaction.atomic():
                # Send email to professional and client
                send_mail("Appointment paid - Scheduling System",
                          f"Your {appointment.start_time.astimezone(get_timezone(request)).strftime('%a, %B %d at %H:%M')} appointment on timezone: {str(get_timezone(request))} has been successfully and paid.",
                          settings.EMAIL_HOST_USER,
                          [appointment.client.email, appointment.professional.email])
                appointment.paid = True
                appointment.save()
        else:
            raise Exception("Payment failed.")

    try:
        fulfill_order()
    except Appointment.DoesNotExist:
        messages.warning(request, "This appointment doesn't exist.")
    except Exception as e:
        if "Payment failed." in str(e):
            messages.warning(request, str(e))
        else:
            print(f"Unhandled exception: {e}")
            messages.warning(
                request, f"An unknown error has occurred: {str(e)}")


@csrf_exempt
def stripe_webhook(request):
    payload = request.body
    sig_header = request.META['HTTP_STRIPE_SIGNATURE']
    event = None

    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, endpoint_secret
        )
    except ValueError as e:
        # Invalid payload
        print('Error parsing payload: {}'.format(str(e)))
        return HttpResponse(status=400)
    except stripe.error.SignatureVerificationError as e:
        # Invalid signature
        print('Error verifying webhook signature: {}'.format(str(e)))
        return HttpResponse(status=400)

    if (event['type'] == 'checkout.session.completed' or
            event['type'] == 'checkout.session.async_payment_succeeded'):
        fulfill_checkout(request, event['data']['object']['id'])

    return HttpResponse(status=200)
