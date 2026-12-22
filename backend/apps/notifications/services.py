from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db import transaction

from .models import Notification


def notify(user_ids, text, link):
    user_ids = list(user_ids)
    Notification.objects.bulk_create(
        [Notification(recipient_id=uid, text=text[:300], link=link) for uid in user_ids]
    )

    def push():
        send = async_to_sync(get_channel_layer().group_send)
        for uid in user_ids:
            send(f"user_{uid}", {"type": "notify"})

    # robust: a Redis problem must not break the bid or message itself.
    transaction.on_commit(push, robust=True)
