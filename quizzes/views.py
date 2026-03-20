import logging
from django.utils import timezone
from django.core.cache import cache
from django.conf import settings
from django.db import transaction
from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.pagination import PageNumberPagination
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiResponse
from drf_spectacular.types import OpenApiTypes

from .models import Quiz, Question, Choice
from .serializers import (
    QuizCreateSerializer, QuizListSerializer, QuizDetailSerializer, QuizUpdateSerializer
)
from .ai_service import GeminiQuizGenerator
from users.permissions import IsOwnerOrAdmin

logger = logging.getLogger(__name__)


class QuizListCreateView(APIView):
    permission_classes = [IsAuthenticatedOrReadOnly]

    @extend_schema(
        parameters=[
            OpenApiParameter('topic', OpenApiTypes.STR, description='Filter by topic'),
            OpenApiParameter('difficulty', OpenApiTypes.STR, description='easy | medium | hard'),
            OpenApiParameter('page', OpenApiTypes.INT, description='Page number'),
        ],
        responses={200: QuizListSerializer(many=True)},
        description='List all public ready quizzes. Supports topic and difficulty filters.'
    )
    def get(self, request):
        page = request.query_params.get('page', 1)
        topic = request.query_params.get('topic', '')
        difficulty = request.query_params.get('difficulty', '')

        qs = Quiz.objects.filter(status='ready', is_public=True).select_related('creator')
        if topic:
            qs = qs.filter(topic__icontains=topic)
        if difficulty:
            qs = qs.filter(difficulty=difficulty)

        paginator = PageNumberPagination()
        paginator.page_size = 20
        result_page = paginator.paginate_queryset(qs, request)
        serializer = QuizListSerializer(result_page, many=True)
        return paginator.get_paginated_response(serializer.data)

    @extend_schema(
        request=QuizCreateSerializer,
        responses={201: QuizDetailSerializer, 503: OpenApiResponse(description='AI generation failed')},
        description='Create a quiz. AI generates questions automatically using Google Gemini.'
    )
    def post(self, request):
        serializer = QuizCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        with transaction.atomic():
            quiz = serializer.save(creator=request.user, status='generating')

        try:
            generator = GeminiQuizGenerator()
            questions_data = generator.generate_questions(
                topic=quiz.topic,
                count=quiz.question_count,
                difficulty=quiz.difficulty,
            )
            self._save_questions(quiz, questions_data)
            quiz.status = 'ready'
            quiz.ai_model_used = settings.GEMINI_MODEL
            quiz.save(update_fields=['status', 'ai_model_used'])
            self._update_quiz_creator_stats(request.user)
            cache.clear()
            return Response(QuizDetailSerializer(quiz).data, status=status.HTTP_201_CREATED)

        except Exception as e:
            logger.error(f'AI generation failed for quiz {quiz.id}: {e}')
            quiz.status = 'failed'
            quiz.error_message = str(e)
            quiz.save(update_fields=['status', 'error_message'])
            return Response({
                'error': 'AI question generation failed. Please try again later.',
                'quiz_id': quiz.id,
                'detail': str(e),
            }, status=status.HTTP_503_SERVICE_UNAVAILABLE)

    @staticmethod
    def _save_questions(quiz, questions_data):
        questions = []
        for i, q_data in enumerate(questions_data):
            q = Question(
                quiz=quiz,
                text=q_data['question'],
                question_type=q_data.get('question_type', 'mcq'),
                explanation=q_data.get('explanation', ''),
                points=1,
                order=i + 1,
            )
            questions.append(q)
        Question.objects.bulk_create(questions)
        saved_questions = list(quiz.questions.order_by('order'))

        choices = []
        for q_obj, q_data in zip(saved_questions, questions_data):
            for j, c_data in enumerate(q_data.get('choices', [])):
                choices.append(Choice(
                    question=q_obj,
                    text=c_data['text'],
                    is_correct=c_data.get('is_correct', False),
                    order=j + 1,
                ))
        Choice.objects.bulk_create(choices)

    @staticmethod
    def _update_quiz_creator_stats(user):
        from analytics.models import UserStats
        stats, _ = UserStats.objects.get_or_create(user=user)
        stats.quizzes_created += 1
        stats.last_activity = timezone.now()
        stats.save(update_fields=['quizzes_created', 'last_activity'])


class MyQuizListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = QuizListSerializer

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return Quiz.objects.none()
        return Quiz.objects.filter(creator=self.request.user).select_related('creator')


class QuizDetailView(APIView):
    permission_classes = [IsAuthenticatedOrReadOnly]

    def _get_quiz(self, pk):
        try:
            return Quiz.objects.select_related('creator').prefetch_related(
                'questions__choices'
            ).get(pk=pk)
        except Quiz.DoesNotExist:
            return None

    @extend_schema(responses={200: QuizDetailSerializer}, description='Get quiz detail with all questions.')
    def get(self, request, pk):
        quiz = self._get_quiz(pk)
        if not quiz:
            return Response({'error': 'Quiz not found.'}, status=status.HTTP_404_NOT_FOUND)
        if not quiz.is_public and quiz.creator != request.user and not request.user.is_admin:
            return Response({'error': 'Access denied.'}, status=status.HTTP_403_FORBIDDEN)
        return Response(QuizDetailSerializer(quiz).data)

    @extend_schema(request=QuizUpdateSerializer, responses={200: QuizDetailSerializer},
                   description='Update quiz metadata (owner or admin only).')
    def put(self, request, pk):
        quiz = self._get_quiz(pk)
        if not quiz:
            return Response({'error': 'Quiz not found.'}, status=status.HTTP_404_NOT_FOUND)
        if quiz.creator != request.user and not request.user.is_admin:
            return Response({'error': 'Access denied.'}, status=status.HTTP_403_FORBIDDEN)
        serializer = QuizUpdateSerializer(quiz, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        cache.clear()
        return Response(QuizDetailSerializer(quiz).data)

    def patch(self, request, pk):
        return self.put(request, pk)

    @extend_schema(responses={204: None}, description='Delete quiz (owner or admin only).')
    def delete(self, request, pk):
        quiz = self._get_quiz(pk)
        if not quiz:
            return Response({'error': 'Quiz not found.'}, status=status.HTTP_404_NOT_FOUND)
        if quiz.creator != request.user and not request.user.is_admin:
            return Response({'error': 'Access denied.'}, status=status.HTTP_403_FORBIDDEN)
        quiz.delete()
        cache.clear()
        return Response({'message': 'Quiz deleted.'}, status=status.HTTP_204_NO_CONTENT)


class AdminQuizListView(generics.ListAPIView):
    from users.permissions import IsAdmin
    permission_classes = [IsAuthenticated, IsAdmin]
    serializer_class = QuizListSerializer

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return Quiz.objects.none()
        return Quiz.objects.all().select_related('creator')


class RegenerateQuizView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=None,
        responses={200: QuizDetailSerializer, 503: OpenApiResponse(description='AI generation failed')},
        description='Retry AI question generation for a failed quiz (owner or admin only).'
    )
    def post(self, request, pk):
        try:
            quiz = Quiz.objects.get(pk=pk)
        except Quiz.DoesNotExist:
            return Response({'error': 'Quiz not found.'}, status=status.HTTP_404_NOT_FOUND)

        if quiz.creator != request.user and not request.user.is_admin:
            return Response({'error': 'Access denied.'}, status=status.HTTP_403_FORBIDDEN)
        if quiz.status == 'ready':
            return Response({'error': 'Quiz is already generated.'}, status=status.HTTP_400_BAD_REQUEST)

        quiz.questions.all().delete()
        quiz.status = 'generating'
        quiz.error_message = ''
        quiz.save(update_fields=['status', 'error_message'])

        try:
            generator = GeminiQuizGenerator()
            questions_data = generator.generate_questions(quiz.topic, quiz.question_count, quiz.difficulty)
            QuizListCreateView._save_questions(quiz, questions_data)
            quiz.status = 'ready'
            quiz.ai_model_used = settings.GEMINI_MODEL
            quiz.save(update_fields=['status', 'ai_model_used'])
            return Response(QuizDetailSerializer(quiz).data)
        except Exception as e:
            quiz.status = 'failed'
            quiz.error_message = str(e)
            quiz.save(update_fields=['status', 'error_message'])
            return Response({'error': str(e)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
