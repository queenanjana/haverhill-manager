from django.urls import path

from rewards import views

urlpatterns = [
    path("points/balances", views.BalancesView.as_view()),
    path("points/ledger-entries", views.LedgerEntriesView.as_view()),
    path("reward-settings", views.RewardSettingsView.as_view()),
]
