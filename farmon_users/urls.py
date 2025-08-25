from . import views
from rest_framework.routers import SimpleRouter

router = SimpleRouter()
router.register('',views.FarmonUsersViewSet, basename='farmon_users')    

urlpatterns = router.urls

