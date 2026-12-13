from django.urls import path

from notifications import views

urlpatterns = [
    path("me/notification-preferences", views.PreferencesView.as_view()),
    path("push-config", views.PushConfigView.as_view()),
    path("me/push-subscriptions", views.PushSubscriptionsView.as_view()),
    path("me/push-subscriptions/<str:subscription_id>", views.PushSubscriptionView.as_view()),
    path("me/ntfy-subscriptions", views.NtfySubscriptionsView.as_view()),
    path("me/ntfy-subscriptions/<str:subscription_id>", views.NtfySubscriptionView.as_view()),
    path("me/telegram-links", views.TelegramLinksView.as_view()),
    path("me/telegram-links/current", views.TelegramLinkView.as_view()),
]
