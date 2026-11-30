from django.urls import path
from . import views

app_name = "workspace"
urlpatterns = [
    path("workspace/settings/", views.configuration, name="configuration"),
    path("activity/", views.activity, name="activity"),
    path("chat/", views.chat, name="chat"),
    path("chat/updates/", views.chat_updates, name="chat_updates"),
]
