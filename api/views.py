from rest_framework import permissions, viewsets

from events.models import RepairEvent
from repairs.models import Item

from .permissions import IsOwnerOrReadOnly
from .serializers import EventSerializer, ItemSerializer


class EventViewSet(viewsets.ReadOnlyModelViewSet):
    """Public, read-only list of repair events. Organisers manage events through the website."""

    queryset = RepairEvent.objects.select_related('cafe')
    serializer_class = EventSerializer


class ItemViewSet(viewsets.ModelViewSet):
    queryset = Item.objects.select_related('owner').prefetch_related('skills_needed')
    serializer_class = ItemSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsOwnerOrReadOnly]

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)
