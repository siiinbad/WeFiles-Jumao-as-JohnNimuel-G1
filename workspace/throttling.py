from functools import wraps
from django.db import transaction
from django.shortcuts import render
from django.utils import timezone
from django.utils.crypto import salted_hmac
from .models import RateLimitBucket


def consume_limit(identity, limit, seconds):
    key = salted_hmac('wefiles.throttle', identity, algorithm='sha256').hexdigest()
    now = timezone.now()
    with transaction.atomic():
        bucket, _ = RateLimitBucket.objects.select_for_update().get_or_create(key=key, defaults={'started_at': now})
        if (now - bucket.started_at).total_seconds() >= seconds:
            bucket.started_at, bucket.count = now, 0
        if bucket.count >= limit:
            return False
        bucket.count += 1
        bucket.save(update_fields=['started_at', 'count'])
    return True


def rate_limit(scope, limit=5, seconds=900):
    def decorate(view):
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            if request.method == 'POST':
                identity = str(request.user.pk) if request.user.is_authenticated else request.META.get('REMOTE_ADDR', 'unknown')
                if not consume_limit(f'{scope}:{identity}', limit, seconds):
                    response = render(request, 'errors/error.html', {'code': 429, 'reason': 'Too many attempts. Please wait a few minutes before trying again.'}, status=429)
                    response['Retry-After'] = str(seconds)
                    return response
            return view(request, *args, **kwargs)
        return wrapped
    return decorate
