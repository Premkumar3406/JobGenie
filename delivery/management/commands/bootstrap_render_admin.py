import os

from django.core.management.base import BaseCommand, CommandError

from delivery.models import Customer


class Command(BaseCommand):
    help = 'Create the initial JobGenie admin account on Render.'

    def handle(self, *args, **options):
        if Customer.objects.filter(username__iexact='admin').exists():
            self.stdout.write('Initial admin account already exists.')
            return

        password = os.environ.get('JOBGENIE_INITIAL_ADMIN_PASSWORD', '')
        if len(password) < 12:
            raise CommandError(
                'Set JOBGENIE_INITIAL_ADMIN_PASSWORD to a password '
                'at least 12 characters long.'
            )

        admin = Customer(
            username='admin',
            email='admin@jobgenie.invalid',
            mobile='0000000000',
            address='Admin',
        )
        admin.set_password(password)
        admin.save()
        self.stdout.write('Initial admin account created.')
