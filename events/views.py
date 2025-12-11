from django.shortcuts import render
from rest_framework import viewsets, permissions, filters
from rest_framework.exceptions import PermissionDenied
from rest_framework.pagination import PageNumberPagination
from django_filters.rest_framework import DjangoFilterBackend
from .models import Event, RSVP, Review
from .serializers import EventSerializer, RSVPSerializer, ReviewSerializer
from .permissions import IsOrganizerOrReadOnly, IsInvitedOrPublic
from .models import *
from .serializers import *
# Create your views here.

class StandardResultsSetPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = 'page_size'
    max_page_size = 50

class EventViewSet(viewsets.ModelViewSet):
    queryset = Event.objects.all()
    serializer_class = EventSerializer
    permission_classes = [permissions.IsAuthenticated, IsOrganizerOrReadOnly, IsInvitedOrPublic]
    pagination_class = StandardResultsSetPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['location', 'organizer']
    search_fields = ['title', 'location', 'description', 'organizer__username']
    ordering_fields = ['start_time', 'created_at']

    def get_queryset(self):
        user = self.request.user
        return  (
                Event.objects.filter(is_public=True) | 
                Event.objects.filter(invited_users=user) | 
                Event.objects.filter(organizer=user)
        ).distinct()

    def perform_create(self, serializer):
        serializer.save(organizer=self.request.user)


class RSVPViewSet(viewsets.ModelViewSet):
    serializer_class = RSVPSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        event_id = self.kwargs.get('event_pk')
        return RSVP.objects.filter(event_id=event_id)

    def perform_create(self, serializer):
        user = self.request.user
        event = serializer.validated_data['event']
        if RSVP.objects.filter(user=user, event=event).exists():
            raise serializers.ValidationError("You have already RSVPed to this event.")
        serializer.save(user=user)

    def perform_update(self, serializer):
        if self.get_object().user != self.request.user:
            raise PermissionDenied("You can only update your own RSVP.")
        serializer.save()


class ReviewViewSet(viewsets.ModelViewSet):
    serializer_class = ReviewSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        event_id = self.kwargs.get('event_pk')
        return Review.objects.filter(event_id=event_id)

    def perform_create(self, serializer):
        event = serializer.validated_data['event']
        user = self.request.user
        if Review.objects.filter(event=event, user=user).exists():
            raise serializers.ValidationError("You have already reviewed this event.")
        serializer.save(user=user)

