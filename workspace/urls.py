from django.urls import path
from . import views

app_name = "workspace"
urlpatterns = [path("activity/", views.activity, name="activity")]
