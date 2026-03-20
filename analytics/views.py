import logging
from django.core.cache import cache
from django.db.models import Avg, Max, Min, Count
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import extend_schema, OpenApiResponse

from .models import UserStats
from .serializers import UserStatsSerializer, LeaderboardSerializer, QuizAnalyticsSerializer
from users.permissions import IsAdmin

logger = logging.getLogger(__name__)

LEADERBOARD_CACHE_KEY = 'leaderboard_top50'
LEADERBOARD_CACHE_TTL = 600  # 10 minutes


class UserStatsView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses={200: UserStatsSerializer},
        description='Get current user personal stats (attempts, score averages, accuracy).'
    )
    def get(self, request):
        stats, _ = UserStats.objects.get_or_create(user=request.user)
        return Response(UserStatsSerializer(stats).data)


class LeaderboardView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses={200: LeaderboardSerializer(many=True)},
        description='Top 50 users ranked by total points earned. Cached for 10 minutes.'
    )
    def get(self, request):
        cached = cache.get(LEADERBOARD_CACHE_KEY)
        if cached is not None:
            return Response(cached)

        top_stats = UserStats.objects.filter(
            completed_attempts__gt=0
        ).select_related('user').order_by('-total_points_earned')[:50]

        ranks = {stat.user_id: i + 1 for i, stat in enumerate(top_stats)}
        serializer = LeaderboardSerializer(top_stats, many=True, context={'ranks': ranks})
        data = serializer.data
        cache.set(LEADERBOARD_CACHE_KEY, data, LEADERBOARD_CACHE_TTL)
        return Response(data)


class QuizAnalyticsView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses={200: QuizAnalyticsSerializer},
        description='Per-quiz analytics: attempt count, avg/best/worst score. Owner or admin only.'
    )
    def get(self, request, quiz_id):
        from quizzes.models import Quiz
        from attempts.models import QuizAttempt

        try:
            quiz = Quiz.objects.get(pk=quiz_id)
        except Quiz.DoesNotExist:
            return Response({'error': 'Quiz not found.'}, status=status.HTTP_404_NOT_FOUND)

        if quiz.creator != request.user and not request.user.is_admin:
            return Response({'error': 'Access denied.'}, status=status.HTTP_403_FORBIDDEN)

        completed_attempts = QuizAttempt.objects.filter(quiz=quiz, status='completed')
        agg = completed_attempts.aggregate(
            avg_score=Avg('score'),
            best_score=Max('score'),
            worst_score=Min('score'),
            total=Count('id'),
        )

        total_attempts = QuizAttempt.objects.filter(quiz=quiz).count()
        total_pts = quiz.total_points or 1

        def pct(raw):
            if raw is None:
                return 0.0
            return round((raw / total_pts) * 100, 2)

        data = {
            'quiz_id': quiz.id,
            'quiz_title': quiz.title,
            'total_attempts': total_attempts,
            'completed_attempts': agg['total'] or 0,
            'avg_score_percentage': pct(agg['avg_score']),
            'best_score_percentage': pct(agg['best_score']),
            'worst_score_percentage': pct(agg['worst_score']),
            'easy_question_accuracy': 0.0,
            'difficulty': quiz.difficulty,
        }
        return Response(QuizAnalyticsSerializer(data).data)


class AdminUserHistoryView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]

    @extend_schema(
        responses={200: UserStatsSerializer},
        description='Admin: view any user\'s stats by user ID.'
    )
    def get(self, request, user_id):
        try:
            stats = UserStats.objects.select_related('user').get(user_id=user_id)
        except UserStats.DoesNotExist:
            return Response({'error': 'No stats found for this user.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(UserStatsSerializer(stats).data)
