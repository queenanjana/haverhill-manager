from django.urls import path

from members import views

urlpatterns = [
    path("members", views.MembersView.as_view()),
    path("members/<str:member_id>", views.MemberView.as_view()),
]
