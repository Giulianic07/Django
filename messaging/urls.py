
from django.urls import path
from . import views

app_name = "messaging"

urlpatterns = [
    path("", views.people, name="people"),

    path("join/", views.join, name="join"),

    path("inbox/", views.inbox, name="inbox"),

    path(
        "connect/<int:profile_id>/",
        views.start_professional_conversation,
        name="start_professional_conversation"
    ),

    path(
        "heartbeat/",
        views.heartbeat,
        name="heartbeat"
    ),

    path(
        "leave/",
        views.leave,
        name="leave"
    ),

    path(
        "start/<uuid:profile_id>/",
        views.start_conversation,
        name="start_conversation"
    ),

    path(
        "chat/<int:conversation_id>/",
        views.chat,
        name="chat"
    ),
]