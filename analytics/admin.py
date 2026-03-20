from django.contrib import admin
from .models import UserStats


@admin.register(UserStats)
class UserStatsAdmin(admin.ModelAdmin):
    list_display = ('user', 'total_attempts', 'completed_attempts', 'total_points_earned',
                    'avg_score_percentage', 'best_score_percentage', 'last_activity')
    search_fields = ('user__email', 'user__username')
    readonly_fields = ('user',)
