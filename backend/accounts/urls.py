from django.urls import path

from accounts import views

urlpatterns = [
    path("auth/sessions", views.SignInView.as_view()),
    path("auth/sessions/current", views.CurrentSessionView.as_view()),
    path("auth/mfa-verifications", views.MfaVerificationView.as_view()),
    path("auth/mfa-challenges/<str:challenge_id>/resends", views.ChallengeResendView.as_view()),
    path("invitation-tokens/<str:token>", views.InvitationTokenView.as_view()),
    path("invitation-tokens/<str:token>/acceptances", views.InvitationAcceptanceView.as_view()),
    path("me", views.MeView.as_view()),
]
