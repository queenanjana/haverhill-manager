from django.urls import path

from reports import views

urlpatterns = [
    path("reports/completion", views.report_view("completion").as_view()),
    path("reports/practice", views.report_view("practice").as_view()),
    path("reports/streaks", views.report_view("streaks").as_view()),
    path("reports/summary", views.report_view("summary").as_view()),
    path("reports/exports", views.ExportsView.as_view()),
]
