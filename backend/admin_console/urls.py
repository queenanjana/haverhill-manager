from django.urls import path

from admin_console import views

urlpatterns = [
    path("admin/users", views.UsersView.as_view()),
    path("admin/users/<str:user_id>", views.UserView.as_view()),
    path("admin/users/<str:user_id>/session-revocations", views.SessionRevocationsView.as_view()),
    path("admin/settings", views.SettingsView.as_view()),
    path("admin/test-messages", views.TestMessagesView.as_view()),
    path("admin/audit-events", views.AuditEventsView.as_view()),
    path("admin/notifications", views.NotificationsView.as_view()),
    path("admin/backups", views.BackupsView.as_view()),
    path("admin/backups/<str:backup_id>/file", views.BackupFileView.as_view()),
]
