from rest_framework import serializers

from events.models import RepairEvent
from repairs.models import Item
from skills.models import Skill


class EventSerializer(serializers.ModelSerializer):
    cafe = serializers.StringRelatedField()
    city = serializers.CharField(source='cafe.city', read_only=True)
    spots_left = serializers.IntegerField(read_only=True)

    class Meta:
        model = RepairEvent
        fields = ('id', 'title', 'cafe', 'city', 'starts_at', 'ends_at', 'capacity', 'spots_left')


class ItemSerializer(serializers.ModelSerializer):
    owner = serializers.ReadOnlyField(source='owner.username')
    skills_needed = serializers.SlugRelatedField(slug_field='slug', queryset=Skill.objects.all(), many=True, required=False)

    class Meta:
        model = Item
        fields = ('id', 'title', 'description', 'weight_kg', 'skills_needed', 'status', 'owner', 'created_at')
        read_only_fields = ('status', 'created_at')  # status only changes through bookings and repair logs
