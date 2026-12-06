from django.contrib.auth.tokens import PasswordResetTokenGenerator


class VerificationTokenGenerator(PasswordResetTokenGenerator):
    key_salt = "wefiles.submission.email.verification"

    def _make_hash_value(self, user, timestamp):
        return f"{user.pk}:{user.email}:{user.pending_email}:{user.email_verified_at}:{user.password}:{timestamp}"


verification_token = VerificationTokenGenerator()
