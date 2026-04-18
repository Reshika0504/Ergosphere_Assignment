from rest_framework.routers import DefaultRouter
from django.urls import path

from .views import AskQuestionView, BookViewSet, ChatHistoryView, StatsView, health_check


router = DefaultRouter()
router.register("books", BookViewSet, basename="books")


urlpatterns = router.urls + [
    path("ask/", AskQuestionView.as_view(), name="ask-question"),
    path("chat-history/", ChatHistoryView.as_view(), name="chat-history"),
    path("stats/", StatsView.as_view(), name="stats"),
    path("health/", health_check, name="health-check"),
]

