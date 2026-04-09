from django.contrib.sessions.models import Session
from django.db.models.signals import post_delete
from django.dispatch import receiver


@receiver(post_delete, sender=Session)
def deactivate_anonymous_chats_on_session_delete(sender, instance, **kwargs):
    """
    When a session is deleted (expired session cleaned up via clearsessions,
    or explicitly flushed), mark all anonymous chats tied to it as inactive.
    """
    from .models import Chat, FileAttachment

    chats = Chat.objects.filter(session_key=instance.session_key, user=None)
    chats.filter(is_active=True).update(is_active=False)
    FileAttachment.objects.filter(
        conversation__in=chats, is_relevant=True
    ).update(is_relevant=False)
