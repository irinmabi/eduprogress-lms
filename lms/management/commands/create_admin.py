from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
import os

class Command(BaseCommand):
    def handle(self, *args, **kwargs):
        username = os.environ.get('ADMIN_USERNAME', 'admin')
        password = os.environ.get('ADMIN_PASSWORD', 'changeme123')
        email = os.environ.get('ADMIN_EMAIL', 'admin@example.com')
        if not User.objects.filter(username=username).exists():
            User.objects.create_superuser(username, email, password)
            self.stdout.write(f"Superuser '{username}' created.")
        else:
            self.stdout.write(f"Superuser '{username}' already exists.")