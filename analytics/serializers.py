from rest_framework import serializers
from .models import UserStats
import django.contrib.auth as auth_module

User = auth_module.get_user_model()


class UserStatsSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    accuracy = serializers.FloatField(read_only=True)

    class Meta:
        model = UserStats
        fields = ('username', 'total_attempts', 'completed_attempts', 'total_correct',
                  'total_questions_answered', 'total_points_earned', 'quizzes_created',
                  'avg_score_percentage', 'best_score_percentage', 'accuracy', 'last_activity')


class LeaderboardSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    rank = serializers.SerializerMethodField()

    class Meta:
        model = UserStats
        fields = ('rank', 'username', 'total_points_earned', 'avg_score_percentage',
                  'completed_attempts', 'best_score_percentage')

    def get_rank(self, obj):
        return self.context.get('ranks', {}).get(obj.user_id, '-')


class QuizAnalyticsSerializer(serializers.Serializer):
    quiz_id = serializers.IntegerField()
    quiz_title = serializers.CharField()
    total_attempts = serializers.IntegerField()
    completed_attempts = serializers.IntegerField()
    avg_score_percentage = serializers.FloatField()
    best_score_percentage = serializers.FloatField()
    worst_score_percentage = serializers.FloatField()
    easy_question_accuracy = serializers.FloatField()
    difficulty = serializers.CharField()
