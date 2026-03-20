from django.urls import path
from users.views import (
    UserProfileView, ChangePasswordView,
    AdminUserListView, AdminUserDetailView,
)
from attempts.views import UserAttemptListView

urlpatterns = [
    path('me/', UserProfileView.as_view(), name='user-profile'),
    path('me/change-password/', ChangePasswordView.as_view(), name='change-password'),
    path('me/attempts/', UserAttemptListView.as_view(), name='my-attempts'),

    # Admin routes
    path('admin/list/', AdminUserListView.as_view(), name='admin-user-list'),
    path('admin/<int:pk>/', AdminUserDetailView.as_view(), name='admin-user-detail'),
]
