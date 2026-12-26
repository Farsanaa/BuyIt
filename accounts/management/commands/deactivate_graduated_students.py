from django.core.management.base import BaseCommand

from accounts.utils import deactivate_graduated_students


class Command(BaseCommand):
    help = "Deactivate student accounts whose graduation date has passed."

    def handle(self, *args, **options):
        count = deactivate_graduated_students()

        self.stdout.write(
            self.style.SUCCESS(
                f"Successfully deactivated {count} graduated student account(s)."
            )
        )