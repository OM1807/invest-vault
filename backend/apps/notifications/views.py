from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Notification


class NotificationView(APIView):
    def get(self, request):
        mine = Notification.objects.filter(recipient=request.user)
        return Response({
            "unread": mine.filter(is_read=False).count(),
            "results": list(mine.values("id", "text", "link", "is_read", "created_at")[:20]),
        })

    def post(self, request):
        """Mark one notification (send "id") or all of them as read."""
        mine = Notification.objects.filter(recipient=request.user)
        pk = request.data.get("id")
        if pk is not None:
            mine = mine.filter(pk=pk) if str(pk).isdigit() else mine.none()
        mine.update(is_read=True)
        return Response(status=204)
