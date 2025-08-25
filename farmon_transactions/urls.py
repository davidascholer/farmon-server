from . import views
from rest_framework.routers import SimpleRouter

router = SimpleRouter()
router.register('',views.FarmonTransactionsViewSet, basename='farmon_transactions')    

urlpatterns = router.urls

