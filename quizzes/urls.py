from django.urls import path
from .views import (
    QuizListCreateView, QuizDetailView, MyQuizListView,
    AdminQuizListView, RegenerateQuizView,
)
from attempts.views import StartAttemptView

urlpatterns = [
    path('', QuizListCreateView.as_view(), name='quiz-list-create'),
    path('my/', MyQuizListView.as_view(), name='my-quizzes'),
    path('admin/', AdminQuizListView.as_view(), name='admin-quiz-list'),
    path('<int:pk>/', QuizDetailView.as_view(), name='quiz-detail'),
    path('<int:pk>/regenerate/', RegenerateQuizView.as_view(), name='quiz-regenerate'),
    path('<int:quiz_id>/attempts/', StartAttemptView.as_view(), name='start-attempt'),
]
