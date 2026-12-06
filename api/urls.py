from rest_framework.routers import DefaultRouter

from .views import EventViewSet, ItemViewSet

router = DefaultRouter()
router.register('events', EventViewSet)
router.register('items', ItemViewSet)

app_name = 'api'
urlpatterns = router.urls
