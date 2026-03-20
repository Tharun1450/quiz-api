from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView, SpectacularRedocView

urlpatterns = [
    # Redirect base URL to API docs automatically
    path('', RedirectView.as_view(url='/api/docs/', permanent=False)),
    
    path('admin/', admin.site.urls),

    # API v1
    path('api/v1/auth/', include('users.urls.auth')),
    path('api/v1/users/', include('users.urls.users')),
    path('api/v1/quizzes/', include('quizzes.urls')),
    path('api/v1/attempts/', include('attempts.urls')),
    path('api/v1/analytics/', include('analytics.urls')),

    # OpenAPI / Swagger
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
]
