from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.chat.models import Message

from .models import Notification
from .services import notify


@receiver(post_save, sender=Message)
def message_created(sender, instance, created, **kwargs):
    if not created:
        return
    conversation = instance.conversation
    for user_id in (conversation.founder_id, conversation.investor_id):
        if user_id == instance.sender_id:
            continue
        link = f"/chat/{conversation.id}"
        # Keep one unread notification per conversation instead of one per message.
        Notification.objects.filter(recipient_id=user_id, link=link, is_read=False).delete()
        notify([user_id], f"New message from {instance.sender.first_name}", link)
