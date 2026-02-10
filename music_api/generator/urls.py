from rest_framework.routers import DefaultRouter
from django.urls import path
from .views import UserViewSet, GenerateMusicViewSet, home, app

router = DefaultRouter()
router.register(r'user', UserViewSet, basename='user')
router.register(r'music', GenerateMusicViewSet, basename='music')

urlpatterns = [
    path('', home, name='home'),
    path('app/', app, name='app'),
] + router.urls
