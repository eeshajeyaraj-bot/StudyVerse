from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from django.db.models import Q
from .models import FriendRequest, RoomMembership


class StudyChatConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        self.user = self.scope.get("user")
        if not self.user or not self.user.is_authenticated:
            await self.close()
            return

        route = self.scope["url_route"]["kwargs"]
        if "room_id" in route:
            self.chat_type = "room"
            self.room_id = int(route["room_id"])
            allowed = await self.can_access_room()
            self.group_name = f"room_{self.room_id}"
        else:
            self.chat_type = "direct"
            self.other_user_id = int(route["user_id"])
            if self.other_user_id == self.user.pk:
                await self.close()
                return
            allowed = await self.can_access_direct_chat()
            low, high = sorted([self.user.pk, self.other_user_id])
            self.group_name = f"dm_{low}_{high}"

        if not allowed:
            await self.close()
            return

        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    @database_sync_to_async
    def can_access_room(self):
        return RoomMembership.objects.filter(room_id=self.room_id, user=self.user).exists()

    @database_sync_to_async
    def can_access_direct_chat(self):
        return FriendRequest.objects.filter(
            Q(from_user_id=self.user.pk, to_user_id=self.other_user_id)
            | Q(from_user_id=self.other_user_id, to_user_id=self.user.pk),
            status="accepted",
        ).exists()

    async def disconnect(self, close_code):
        if hasattr(self, "group_name"):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def chat_event(self, event):
        # Re-check permissions for every broadcast so revoked memberships/friendships
        # stop receiving new messages without waiting for a reconnect.
        allowed = await (
            self.can_access_room() if self.chat_type == "room"
            else self.can_access_direct_chat()
        )
        if not allowed:
            await self.close()
            return
        await self.send_json(event["payload"])

    async def receive_json(self, content, **kwargs):
        # Messages are saved through CSRF-protected HTTP forms; WebSockets only push updates.
        return
