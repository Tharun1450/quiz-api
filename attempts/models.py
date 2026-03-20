from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator


class QuizAttempt(models.Model):
    STATUS_CHOICES = (
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('abandoned', 'Abandoned'),
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='attempts'
    )
    quiz = models.ForeignKey('quizzes.Quiz', on_delete=models.CASCADE, related_name='attempts')
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='in_progress', db_index=True)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    score = models.FloatField(default=0.0, validators=[MinValueValidator(0.0)])
    total_points = models.PositiveIntegerField(default=0)
    correct_answers = models.PositiveIntegerField(default=0)
    time_taken_seconds = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        db_table = 'quiz_attempts'
        ordering = ['-started_at']
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['quiz', 'status']),
        ]

    def __str__(self):
        return f'{self.user.username} → {self.quiz.title} [{self.status}]'

    @property
    def score_percentage(self):
        if self.total_points == 0:
            return 0.0
        return round((self.score / self.total_points) * 100, 2)

    @property
    def answered_count(self):
        return self.answers.count()


class AttemptAnswer(models.Model):
    attempt = models.ForeignKey(QuizAttempt, on_delete=models.CASCADE, related_name='answers')
    question = models.ForeignKey('quizzes.Question', on_delete=models.CASCADE, related_name='answers')
    selected_choice = models.ForeignKey(
        'quizzes.Choice', on_delete=models.SET_NULL, null=True, blank=True, related_name='selected_in'
    )
    is_correct = models.BooleanField(default=False)
    points_earned = models.FloatField(default=0.0)
    answered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'attempt_answers'
        unique_together = ('attempt', 'question')

    def __str__(self):
        return f'Attempt#{self.attempt_id} Q#{self.question_id} → {"✓" if self.is_correct else "✗"}'
