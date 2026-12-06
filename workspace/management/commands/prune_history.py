from datetime import timedelta
from django.conf import settings
from django.contrib.sessions.models import Session
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from workspace.models import ActivityLog, RateLimitBucket


class Command(BaseCommand):
    help = 'Apply configured history retention and clear expired sessions; schedule daily.'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, **options):
        now = timezone.now()
        auth = ['login', 'logout']
        targets = [
            ('Authentication activity', ActivityLog.objects.filter(action__in=auth, created_at__lt=now-timedelta(days=settings.SECURITY_RETENTION_DAYS))),
            ('Workspace activity', ActivityLog.objects.exclude(action__in=auth).filter(created_at__lt=now-timedelta(days=settings.ACTIVITY_RETENTION_DAYS))),
            ('Expired rate limits', RateLimitBucket.objects.filter(started_at__lt=now-timedelta(days=1))),
            ('Expired sessions', Session.objects.filter(expire_date__lt=now)),
        ]
        with transaction.atomic():
            for label, query in targets:
                count = query.count()
                if not options['dry_run']:
                    query.delete()
                self.stdout.write(f'{label}: {count}' + (' (dry run)' if options['dry_run'] else ' removed'))
