from django.urls import re_path
from .consumers import StudyChatConsumer

websocket_urlpatterns = [
    re_path(r"ws/rooms/(?P<room_id>\d+)/$", StudyChatConsumer.as_asgi()),
    re_path(r"ws/messages/(?P<user_id>\d+)/$", StudyChatConsumer.as_asgi()),
]
