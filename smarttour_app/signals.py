from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from .models import UserProfile


@receiver(post_save, sender=User)
def sync_user_to_userprofile(sender, instance, created, **kwargs):

    try:
        profile = instance.profile
    except (UserProfile.DoesNotExist, AttributeError):
        return

    target_email = instance.email or ''
    target_password = instance.password or ''

    # Check if either field needs update
    if profile.email != target_email or profile.password != target_password:
        UserProfile.objects.filter(pk=profile.pk).update(
            email=target_email,
            password=target_password,
        )
        profile.email = target_email
        profile.password = target_password
