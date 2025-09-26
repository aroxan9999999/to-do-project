from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView, SpectacularRedocView

from todo.auth_views import RegisterView, ObtainAuthTokenDocumented
from todo.views import TaskViewSet, TagViewSet

router = DefaultRouter()
router.register(r"tasks", TaskViewSet, basename="task")
router.register(r"tags", TagViewSet, basename="tag")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api-auth/", include("rest_framework.urls")),

    # API
    path("api/", include(router.urls)),
    path("api/auth/token/", ObtainAuthTokenDocumented.as_view(), name="auth-token"),
    path("api/auth/register/", RegisterView.as_view(), name="auth-register"),

    # Документация
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
]
