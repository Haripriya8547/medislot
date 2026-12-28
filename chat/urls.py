from django.urls import path
from .views import ChatListView, ChatRoomView

urlpatterns = [
    path(
        '',
        ChatListView.as_view(),
        name='chat-list'
    ),

    path(
        '<int:appointment_id>/',
        ChatRoomView.as_view(),
        name='chat-room'
    ),
]