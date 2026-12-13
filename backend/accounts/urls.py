from django.urls import path

from accounts import views, views_invitations, views_me

urlpatterns = [
    path("auth/sessions", views.SignInView.as_view()),
    path("auth/sessions/current", views.CurrentSessionView.as_view()),
    path("auth/mfa-verifications", views.MfaVerificationView.as_view()),
    path("auth/mfa-challenges/<str:challenge_id>/resends", views.ChallengeResendView.as_view()),
    path("auth/password-resets", views_invitations.PasswordResetsView.as_view()),
    path(
        "auth/password-resets/<str:reset_id>/confirmations",
        views_invitations.PasswordResetConfirmationView.as_view(),
    ),
    path("invitation-tokens/<str:token>", views.InvitationTokenView.as_view()),
    path("invitation-tokens/<str:token>/acceptances", views.InvitationAcceptanceView.as_view()),
    path("invitations", views_invitations.InvitationsView.as_view()),
    path("invitations/<str:invitation_id>", views_invitations.InvitationView.as_view()),
    path("invitations/<str:invitation_id>/resends", views_invitations.InvitationResendView.as_view()),
    path("me", views_me.MeView.as_view()),
    path("me/password", views_me.MyPasswordView.as_view()),
    path("me/trusted-devices", views_me.TrustedDevicesView.as_view()),
    path("me/trusted-devices/<str:device_id>", views_me.TrustedDeviceView.as_view()),
]
