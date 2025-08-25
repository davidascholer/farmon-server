# These urls are in addition to the built in Djosr urls.

from django.contrib import admin
from django.urls import path
from . import views
from rest_framework.routers import SimpleRouter

router = SimpleRouter()
router.register('profile',views.ProfileViewSet, basename='profile')    
router.register('mfa',views.MFAViewSet, basename='mfa')     
router.register('email',views.EmailViewSet, basename='email')     

urlpatterns = router.urls

