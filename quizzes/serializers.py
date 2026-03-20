from rest_framework import serializers
from .models import Quiz, Question, Choice
import django.contrib.auth as auth_module

User = auth_module.get_user_model()


class ChoiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Choice
        fields = ('id', 'text', 'order')


class ChoiceWithAnswerSerializer(serializers.ModelSerializer):
    """Includes is_correct — used only in result views."""
    class Meta:
        model = Choice
        fields = ('id', 'text', 'is_correct', 'order')


class QuestionSerializer(serializers.ModelSerializer):
    choices = ChoiceSerializer(many=True, read_only=True)

    class Meta:
        model = Question
        fields = ('id', 'text', 'question_type', 'points', 'order', 'choices')


class QuestionWithAnswerSerializer(serializers.ModelSerializer):
    """Includes explanation and correct answers — used in results."""
    choices = ChoiceWithAnswerSerializer(many=True, read_only=True)

    class Meta:
        model = Question
        fields = ('id', 'text', 'question_type', 'points', 'order', 'explanation', 'choices')


class QuizCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Quiz
        fields = ('id', 'title', 'topic', 'description', 'difficulty', 'question_count',
                  'is_public', 'time_limit_minutes')

    def validate_question_count(self, value):
        if not 1 <= value <= 20:
            raise serializers.ValidationError('Question count must be between 1 and 20.')
        return value


class QuizListSerializer(serializers.ModelSerializer):
    creator_username = serializers.CharField(source='creator.username', read_only=True)
    attempt_count = serializers.SerializerMethodField()

    class Meta:
        model = Quiz
        fields = ('id', 'title', 'topic', 'difficulty', 'question_count', 'status',
                  'is_public', 'time_limit_minutes', 'creator_username', 'attempt_count', 'created_at')

    def get_attempt_count(self, obj):
        return obj.attempts.filter(status='completed').count()


class QuizDetailSerializer(serializers.ModelSerializer):
    creator_username = serializers.CharField(source='creator.username', read_only=True)
    questions = QuestionSerializer(many=True, read_only=True)
    total_points = serializers.IntegerField(read_only=True)
    attempt_count = serializers.SerializerMethodField()

    class Meta:
        model = Quiz
        fields = ('id', 'title', 'topic', 'description', 'difficulty', 'question_count',
                  'status', 'is_public', 'time_limit_minutes', 'creator_username',
                  'questions', 'total_points', 'attempt_count', 'ai_model_used', 'created_at', 'updated_at')

    def get_attempt_count(self, obj):
        return obj.attempts.filter(status='completed').count()


class QuizUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Quiz
        fields = ('title', 'description', 'is_public', 'time_limit_minutes')
