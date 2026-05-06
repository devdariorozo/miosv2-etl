from django.urls import include, path
from rest_framework.routers import DefaultRouter
from . import views as asignacion_views

router = DefaultRouter()
router.register(r'cargue', asignacion_views.AsignacionViewSet, basename='clients')
urlpatterns = [
    path('', include(router.urls))
]