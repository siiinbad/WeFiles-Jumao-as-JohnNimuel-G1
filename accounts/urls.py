from django.urls import path
from . import views
from . import recovery
from . import verification
from . import erasure

app_name = "accounts"
urlpatterns = [
    path('delete/', erasure.delete_account, name='delete'),
    path('verify/<uidb64>/<token>/', verification.verify, name='verify'),
    path('verify/resend/', verification.resend, name='resend'),
    path('status/', views.registered, name='status'),
    path("password/reset/", recovery.PasswordResetView.as_view(), name="password_reset"),
    path("password/reset/sent/", recovery.PasswordResetDoneView.as_view(), name="password_reset_done"),
    path("password/reset/<uidb64>/<token>/", recovery.PasswordResetConfirmView.as_view(), name="password_reset_confirm"),
    path("password/reset/complete/", recovery.PasswordResetCompleteView.as_view(), name="password_reset_complete"),
    path("password/change/", recovery.PasswordChangeView.as_view(), name="password_change"),
    path("password/change/done/", recovery.PasswordChangeDoneView.as_view(), name="password_change_done"),
    path("login/", views.login, name="login"),
    path("logout/", views.logout, name="logout"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("dashboard/member/", views.member_dashboard, name="member_dashboard"),
    path("dashboard/admin/", views.admin_dashboard, name="admin_dashboard"),
    path("profile/", views.profile, name="profile"),
    path("manage/", views.account_list, name="account_list"),
    path("manage/<int:pk>/", views.account_access, name="account_access"),
    path("register/", views.register, name="register"),
    path("registered/", views.registered, name="registered"),
]
