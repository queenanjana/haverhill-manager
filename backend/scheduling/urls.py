from django.urls import path

from scheduling import practice_views, views

urlpatterns = [
    path("items", views.ItemsView.as_view()),
    path("items/<str:item_id>", views.ItemView.as_view()),
    path("occurrences", views.OccurrencesView.as_view()),
    path("occurrences/<str:occurrence_id>", views.OccurrenceView.as_view()),
    path("occurrences/<str:occurrence_id>/completions", views.CompletionsView.as_view()),
    path("occurrences/<str:occurrence_id>/completions/current", views.CurrentCompletionView.as_view()),
    path("occurrences/<str:occurrence_id>/skips", views.SkipsView.as_view()),
    path("occurrences/<str:occurrence_id>/cancellations", views.CancellationsView.as_view()),
    path("occurrences/<str:occurrence_id>/acknowledgements", views.AcknowledgementsView.as_view()),
    path("practice-sessions", practice_views.PracticeSessionsView.as_view()),
]
