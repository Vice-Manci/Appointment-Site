from django.urls import path

from . import views


urlpatterns = [
    # App routes
    path("", views.index, name="index"),
    path("services", views.services, name="services"),
    path("services/<int:id>", views.professions, name="professionals"),
    path("services/professional/<int:id>", views.professional, name="professional"),
    path("schedule", views.schedule_appointment, name="schedule"),
    path("appointments", views.account, name="account"),
    path("appointments/detail/<int:appointment_id>", views.display_appointment_details, name="appointments_details"),
    path("appointments/schedule", views.schedule_appointment, name="schedule_appointment"),

    # Authentication routes
    path("accounts/register", views.register, name="register"),
    path("accounts/login", views.login_view, name="login"),
    path("logout", views.logout_view, name="logout"),

    # Stripe related routes
    path("create-checkout-session/<int:appointment_id>", views.create_checkout_session, name="create_checkout_session"),
    path("success/<int:appointment_id>", views.payment_success, name="success"),
    path("cancel/<int:appointment_id>", views.payment_cancelled, name="cancel"),
    path("webhooks/stripe", views.stripe_webhook, name="stripe_webhook"),

    # API Routes
    path("api/schedule/<str:date>", views.my_appointments, name="api_schedule"),
    path("api/appointment/<int:appointment_id>", views.appointment_details, name="api_details"),
    path("api/appointment/schedule/render", views.render_schedule, name="api_render_schedule"),
    path("api/appointment/create", views.create_appointment, name="api_create_appointment"),
]
