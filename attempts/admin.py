from django.contrib import admin
from .models import QuizAttempt, AttemptAnswer


class AttemptAnswerInline(admin.TabularInline):
    model = AttemptAnswer
    extra = 0
    readonly_fields = ('question', 'selected_choice', 'is_correct', 'points_earned', 'answered_at')


@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    list_display = ('user', 'quiz', 'status', 'score', 'total_points', 'correct_answers', 'started_at')
    list_filter = ('status',)
    search_fields = ('user__email', 'quiz__title')
    inlines = [AttemptAnswerInline]
    readonly_fields = ('started_at', 'completed_at')
