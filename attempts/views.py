import logging
from django.utils import timezone
from django.db import transaction
from rest_framework import status, generics
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import extend_schema, OpenApiResponse

from .models import QuizAttempt, AttemptAnswer
from .serializers import SubmitAnswerSerializer, AttemptDetailSerializer, AttemptListSerializer
from quizzes.models import Quiz
from users.permissions import IsOwnerOrAdmin

logger = logging.getLogger(__name__)


class StartAttemptView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=None,
        responses={201: OpenApiResponse(description='Attempt started. Returns attempt_id and questions.')},
        description='Start a new quiz attempt. Returns all questions (without correct answers).'
    )
    def post(self, request, quiz_id):
        try:
            quiz = Quiz.objects.prefetch_related('questions__choices').get(pk=quiz_id, status='ready')
        except Quiz.DoesNotExist:
            return Response({'error': 'Quiz not found or not ready.'}, status=status.HTTP_404_NOT_FOUND)

        existing = QuizAttempt.objects.filter(
            user=request.user, quiz=quiz, status='in_progress'
        ).first()
        if existing:
            serializer = AttemptDetailSerializer(existing)
            return Response({
                'message': 'You already have an in-progress attempt.',
                'attempt': serializer.data,
            }, status=status.HTTP_200_OK)

        attempt = QuizAttempt.objects.create(
            user=request.user,
            quiz=quiz,
            status='in_progress',
            total_points=quiz.total_points or quiz.question_count,
        )

        from quizzes.serializers import QuestionSerializer
        questions = quiz.questions.prefetch_related('choices').order_by('order')
        return Response({
            'attempt_id': attempt.id,
            'quiz_title': quiz.title,
            'quiz_topic': quiz.topic,
            'difficulty': quiz.difficulty,
            'time_limit_minutes': quiz.time_limit_minutes,
            'total_questions': questions.count(),
            'total_points': attempt.total_points,
            'questions': QuestionSerializer(questions, many=True).data,
        }, status=status.HTTP_201_CREATED)


class SubmitAnswerView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=SubmitAnswerSerializer,
        responses={200: OpenApiResponse(description='Answer submitted with is_correct and points_earned.')},
        description='Submit (or update) an answer for a question. Can be called multiple times per question before completing.'
    )
    def post(self, request, attempt_id):
        try:
            attempt = QuizAttempt.objects.get(pk=attempt_id, user=request.user)
        except QuizAttempt.DoesNotExist:
            return Response({'error': 'Attempt not found.'}, status=status.HTTP_404_NOT_FOUND)

        if attempt.status != 'in_progress':
            return Response(
                {'error': f'Attempt is {attempt.status}, cannot submit answers.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = SubmitAnswerSerializer(data=request.data, context={'attempt': attempt})
        serializer.is_valid(raise_exception=True)

        question = serializer.validated_data['question']
        choice = serializer.validated_data['choice']

        answer, created = AttemptAnswer.objects.update_or_create(
            attempt=attempt,
            question=question,
            defaults={
                'selected_choice': choice,
                'is_correct': choice.is_correct,
                'points_earned': question.points if choice.is_correct else 0.0,
            }
        )

        return Response({
            'question_id': question.id,
            'choice_id': choice.id,
            'is_correct': answer.is_correct,
            'points_earned': answer.points_earned,
            'message': 'Answer submitted.' if created else 'Answer updated.',
        })


class CompleteAttemptView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=None,
        responses={200: OpenApiResponse(description='Final score and percentage.')},
        description='Complete the attempt and calculate the final score. Correct answers are revealed in GET /attempts/{id}/.'
    )
    def post(self, request, attempt_id):
        try:
            attempt = QuizAttempt.objects.select_related('quiz', 'user').get(
                pk=attempt_id, user=request.user
            )
        except QuizAttempt.DoesNotExist:
            return Response({'error': 'Attempt not found.'}, status=status.HTTP_404_NOT_FOUND)

        if attempt.status != 'in_progress':
            return Response(
                {'error': f'Attempt already {attempt.status}.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        with transaction.atomic():
            answers = attempt.answers.select_related('question', 'selected_choice')
            total_score = sum(a.points_earned for a in answers)
            correct_count = sum(1 for a in answers if a.is_correct)
            time_taken = int((timezone.now() - attempt.started_at).total_seconds())

            attempt.score = total_score
            attempt.correct_answers = correct_count
            attempt.status = 'completed'
            attempt.completed_at = timezone.now()
            attempt.time_taken_seconds = time_taken
            attempt.save()

            self._update_user_stats(attempt)

        return Response({
            'attempt_id': attempt.id,
            'status': 'completed',
            'score': attempt.score,
            'total_points': attempt.total_points,
            'score_percentage': attempt.score_percentage,
            'correct_answers': attempt.correct_answers,
            'total_questions': attempt.quiz.question_count,
            'time_taken_seconds': attempt.time_taken_seconds,
            'message': f'Quiz completed! See full breakdown at /api/v1/attempts/{attempt.id}/',
        })

    @staticmethod
    def _update_user_stats(attempt):
        from analytics.models import UserStats
        stats, _ = UserStats.objects.get_or_create(user=attempt.user)
        stats.total_attempts += 1
        stats.completed_attempts += 1
        stats.total_correct += attempt.correct_answers
        stats.total_questions_answered += attempt.answers.count()
        stats.total_points_earned += attempt.score
        stats.last_activity = timezone.now()

        all_completed = QuizAttempt.objects.filter(user=attempt.user, status='completed')
        if all_completed.exists():
            score_pcts = [a.score_percentage for a in all_completed]
            stats.avg_score_percentage = round(sum(score_pcts) / len(score_pcts), 2)
            stats.best_score_percentage = round(max(score_pcts), 2)

        stats.save()


class AttemptDetailView(generics.RetrieveAPIView):
    permission_classes = [IsAuthenticated, IsOwnerOrAdmin]
    serializer_class = AttemptDetailSerializer

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return QuizAttempt.objects.none()
        return QuizAttempt.objects.select_related(
            'user', 'quiz'
        ).prefetch_related(
            'answers__question__choices',
            'answers__selected_choice',
        )

    def get_object(self):
        obj = super().get_object()
        self.check_object_permissions(self.request, obj)
        return obj


class UserAttemptListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = AttemptListSerializer

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return QuizAttempt.objects.none()
        qs = QuizAttempt.objects.filter(user=self.request.user).select_related('quiz')
        status_filter = self.request.query_params.get('status')
        if status_filter:
            qs = qs.filter(status=status_filter)
        return qs
