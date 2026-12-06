from datetime import timedelta
from io import StringIO
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone
from workspace.models import ActivityLog, RateLimitBucket


class RetentionTests(TestCase):
    @override_settings(SECURITY_RETENTION_DAYS=30, ACTIVITY_RETENTION_DAYS=90)
    def test_pruning_respects_different_retention_windows_and_dry_run(self):
        def event(action, days):
            row = ActivityLog.objects.create(actor_label='Sample', action=action, entity_type='test')
            ActivityLog.objects.filter(pk=row.pk).update(created_at=timezone.now()-timedelta(days=days))
            return row.pk
        expired = event('login', 31)
        keep = event('upload', 31)
        old = event('upload', 91)
        RateLimitBucket.objects.create(key='a'*64, started_at=timezone.now()-timedelta(days=2))
        call_command('prune_history', dry_run=True, stdout=StringIO())
        self.assertEqual(ActivityLog.objects.count(), 3)
        call_command('prune_history', stdout=StringIO())
        self.assertEqual(list(ActivityLog.objects.values_list('pk', flat=True)), [keep])
        self.assertFalse(RateLimitBucket.objects.exists())
