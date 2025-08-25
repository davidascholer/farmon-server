from . import views
from rest_framework.routers import SimpleRouter

router = SimpleRouter()
router.register('',views.FarmonFarmsViewSet, basename='farmon_farms')    

urlpatterns = router.urls

