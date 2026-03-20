from rest_framework import serializers
from .models import QuizAttempt, AttemptAnswer
from quizzes.serializers import QuestionWithAnswerSerializer
from quizzes.models import Choice


class StartAttemptSerializer(serializers.Serializer):
    """No body needed — just POST to start."""
    pass


class SubmitAnswerSerializer(serializers.Serializer):
    question_id = serializers.IntegerField()
    choice_id = serializers.IntegerField()

    def validate(self, attrs):
        from quizzes.models import Question
        attempt = self.context.get('attempt')
        question_id = attrs['question_id']
        choice_id = attrs['choice_id']

        # Question must belong to this quiz
        try:
            question = Question.objects.get(id=question_id, quiz=attempt.quiz)
        except Question.DoesNotExist:
            raise serializers.ValidationError({'question_id': 'Question does not belong to this quiz.'})

        # Choice must belong to this question
        try:
            choice = Choice.objects.get(id=choice_id, question=question)
        except Choice.DoesNotExist:
            raise serializers.ValidationError({'choice_id': 'Choice does not belong to this question.'})

        attrs['question'] = question
        attrs['choice'] = choice
        return attrs


class AttemptAnswerResultSerializer(serializers.ModelSerializer):
    question = QuestionWithAnswerSerializer(read_only=True)
    selected_choice_id = serializers.IntegerField(source='selected_choice.id', allow_null=True, read_only=True)
    selected_choice_text = serializers.CharField(source='selected_choice.text', allow_null=True, read_only=True)

    class Meta:
        model = AttemptAnswer
        fields = ('id', 'question', 'selected_choice_id', 'selected_choice_text',
                  'is_correct', 'points_earned', 'answered_at')


class AttemptDetailSerializer(serializers.ModelSerializer):
    answers = AttemptAnswerResultSerializer(many=True, read_only=True)
    quiz_title = serializers.CharField(source='quiz.title', read_only=True)
    quiz_topic = serializers.CharField(source='quiz.topic', read_only=True)
    score_percentage = serializers.FloatField(read_only=True)
    username = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = QuizAttempt
        fields = ('id', 'username', 'quiz_title', 'quiz_topic', 'status', 'started_at',
                  'completed_at', 'score', 'total_points', 'correct_answers',
                  'score_percentage', 'time_taken_seconds', 'answers')


class AttemptListSerializer(serializers.ModelSerializer):
    quiz_title = serializers.CharField(source='quiz.title', read_only=True)
    quiz_topic = serializers.CharField(source='quiz.topic', read_only=True)
    quiz_difficulty = serializers.CharField(source='quiz.difficulty', read_only=True)
    score_percentage = serializers.FloatField(read_only=True)

    class Meta:
        model = QuizAttempt
        fields = ('id', 'quiz_title', 'quiz_topic', 'quiz_difficulty', 'status',
                  'score', 'total_points', 'score_percentage', 'correct_answers',
                  'started_at', 'completed_at', 'time_taken_seconds')
