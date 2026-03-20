from django.urls import path
from .views import UserStatsView, LeaderboardView, QuizAnalyticsView, AdminUserHistoryView

urlpatterns = [
    path('me/', UserStatsView.as_view(), name='user-stats'),
    path('leaderboard/', LeaderboardView.as_view(), name='leaderboard'),
    path('quizzes/<int:quiz_id>/', QuizAnalyticsView.as_view(), name='quiz-analytics'),
    path('admin/users/<int:user_id>/stats/', AdminUserHistoryView.as_view(), name='admin-user-stats'),
]
