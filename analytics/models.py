from django.db import models
from django.conf import settings


class UserStats(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='stats'
    )
    total_attempts = models.PositiveIntegerField(default=0)
    completed_attempts = models.PositiveIntegerField(default=0)
    total_correct = models.PositiveIntegerField(default=0)
    total_questions_answered = models.PositiveIntegerField(default=0)
    total_points_earned = models.FloatField(default=0.0)
    quizzes_created = models.PositiveIntegerField(default=0)
    avg_score_percentage = models.FloatField(default=0.0)
    best_score_percentage = models.FloatField(default=0.0)
    last_activity = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'user_stats'

    def __str__(self):
        return f'Stats for {self.user.username}'

    @property
    def accuracy(self):
        if self.total_questions_answered == 0:
            return 0.0
        return round((self.total_correct / self.total_questions_answered) * 100, 2)
