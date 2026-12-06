from django.urls import path
from . import views
from . import notifications
from .chat_window import chat_window

app_name = "workspace"
urlpatterns = [
    path('privacy/', views.privacy, name='privacy'),
    path('notifications/', notifications.notification_list, name='notifications'),
    path('notifications/unread/', notifications.unread, name='notifications_unread'),
    path('notifications/read-all/', notifications.read_all, name='notifications_read_all'),
    path('notifications/<uuid:pk>/read/', notifications.mark_read, name='notification_read'),
    path("workspace/settings/", views.configuration, name="configuration"),
    path("activity/", views.activity, name="activity"),
    path("chat/", views.chat, name="chat"),
    path("chat/window/", chat_window, name="chat_window"),
    path("chat/updates/", views.chat_updates, name="chat_updates"),
]
