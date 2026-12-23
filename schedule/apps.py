import os
import sys

from django.apps import AppConfig


class ScheduleConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "schedule"

    def ready(self) -> None:
        if os.getenv("ENABLE_INPROC_SCHEDULER", "0") != "1":
            return

        # Evitar arrancar en comandos CLI (migrate, makemigrations, test, shell, etc.)
        blocked_commands = {
            "migrate",
            "makemigrations",
            "test",
            "collectstatic",
            "shell",
        }
        if any(cmd in sys.argv for cmd in blocked_commands):
            return

        # Con runserver autoreloader, Django ejecuta ready() dos veces; solo interesa el hijo
        if "runserver" in sys.argv and os.environ.get("RUN_MAIN") != "true":
            return

        from .scheduler import start_scheduler

        start_scheduler()
