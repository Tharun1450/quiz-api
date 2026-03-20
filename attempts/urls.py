from django.urls import path
from .views import SubmitAnswerView, CompleteAttemptView, AttemptDetailView

urlpatterns = [
    path('<int:pk>/', AttemptDetailView.as_view(), name='attempt-detail'),
    path('<int:attempt_id>/answer/', SubmitAnswerView.as_view(), name='submit-answer'),
    path('<int:attempt_id>/complete/', CompleteAttemptView.as_view(), name='complete-attempt'),
]
