from django.urls import include, path
from rest_framework.routers import DefaultRouter
from . import views as cargues_views

router = DefaultRouter()
router.register(r'', cargues_views.CargueViewSet, basename='clients')
urlpatterns = [
    path('', include(router.urls))
]