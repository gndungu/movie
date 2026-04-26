from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    ROLE_CHOICES = (
        ('admin', 'Admin'),
        ('user', 'User'),
    )

    # Basic overrides (optional)
    email = models.EmailField(unique=True)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='user')
    # Streaming-specific fields
    is_subscribed = models.BooleanField(default=False)
    subscription_plan = models.CharField(
        max_length=50,
        choices=[
            ('free', 'Free'),
            ('basic', 'Basic'),
            ('premium', 'Premium'),
        ],
        default='free'
    )
    subscription_expiry = models.DateTimeField(null=True, blank=True)

    # Profile
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True)

    # Preferences
    preferred_language = models.CharField(max_length=20, default='en')
    preferred_genre = models.CharField(max_length=50, null=True, blank=True)

    # Watch tracking
    last_seen = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.username