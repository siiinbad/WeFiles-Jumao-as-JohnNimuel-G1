import os
import secrets
import uuid
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from accounts.models import User
from vault.models import Favorite, Folder, VaultFile
from vault.services import save_folder, upload_file
from workspace.services import send_message


class Command(BaseCommand):
    help = 'Create fictional local demo accounts and sample content; never resets existing passwords.'

    def add_arguments(self, parser):
        parser.add_argument('--extra-files', type=int, default=0)

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError('Demo seeding is disabled in production.')
        extra = options['extra_files']
        if not 0 <= extra <= 10000:
            raise CommandError('Choose between 0 and 10000 extra files.')
        password = os.getenv('DEMO_PASSWORD') or secrets.token_urlsafe(24)
        accounts = []
        for username, role in [('demo-admin', 'admin'), ('demo-member', 'member'), ('demo-guest', 'member')]:
            user, created = User.objects.get_or_create(username=username, defaults={
                'email': f'{username}@wefiles.example', 'role': role,
                'account_status': 'APPROVED', 'is_active': True, 'email_verified_at': timezone.now(),
            })
            if created:
                user.set_password(password)
                user.save(update_fields=['password'])
                self.stdout.write(f'Created {username} ({user.email}); password: {password}')
            else:
                self.stdout.write(f'Existing {username} left unchanged.')
            accounts.append(user)
        owner, member, _ = accounts
        folder = Folder.objects.filter(owner=owner, name='Demo shared workspace', parent=None).first()
        if folder is None:
            folder = save_folder(owner, Folder(owner=owner, name='Demo shared workspace', visibility='shared'))
        samples = [('welcome.txt', b'Welcome to your local WeFiles demo.\n'), ('meeting-notes.md', b'# Group meeting\nReview files and discuss the project.\n'), ('task-list.csv', b'Task,Status\nReview requirements,Ready\n')]
        samples.extend((f'scale-{n:05}.txt', f'Demo sample {n}\n'.encode()) for n in range(extra))
        for name, content in samples:
            if not VaultFile.objects.filter(owner=owner, folder=folder, original_name=name).exists():
                upload_file(owner, SimpleUploadedFile(name, content, content_type='text/plain'), folder, 'Fictional local demo content')
        Favorite.objects.get_or_create(user=member, file=folder.files.order_by('pk').first())
        send_message(member, 'Welcome to the demo group. Shared project files are ready to review.', uuid.uuid5(uuid.NAMESPACE_URL, 'wefiles-local-demo-welcome'))
        self.stdout.write('Local demo ready. Existing credentials were not reset.')
