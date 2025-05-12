from django.contrib.auth.models import User
from rest_framework import permissions, viewsets

from .models import SambaGroup, SambaShare, SambaUser, ServerConnection
from .serializers import (
    SambaGroupSerializer,
    SambaShareSerializer,
    SambaUserSerializer,
    ServerConnectionSerializer,
    UserSerializer,
)

# Create your views here.


class IsOwnerOrReadOnly(permissions.BasePermission):
    """
    Custom permission to only allow owners of an object to edit it.
    """

    def has_object_permission(self, request, view, obj):
        # Read permissions are allowed to any request,
        # so we'll always allow GET, HEAD or OPTIONS requests.
        if request.method in permissions.SAFE_METHODS:
            return True

        # Write permissions are only allowed to the owner of the object.
        if hasattr(obj, "user"):
            return obj.user == request.user
        elif hasattr(obj, "server_connection"):
            return obj.server_connection.user == request.user
        return False


class UserViewSet(viewsets.ReadOnlyModelViewSet):
    """
    API endpoint that allows users to be viewed.
    """

    queryset = User.objects.all().order_by("-date_joined")
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        # If the user is not a staff member, they can only see their own user
        if not self.request.user.is_staff:
            return User.objects.filter(id=self.request.user.id)
        return super().get_queryset()


class ServerConnectionViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows server connections to be viewed or edited.
    """

    serializer_class = ServerConnectionSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrReadOnly]

    def get_queryset(self):
        # Users can only see their own server connections
        return ServerConnection.objects.filter(user=self.request.user).order_by("-updated_at")


class SambaUserViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows Samba users to be viewed or edited.
    """

    serializer_class = SambaUserSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrReadOnly]

    def get_queryset(self):
        # Users can only see Samba users for their own server connections
        return SambaUser.objects.filter(server_connection__user=self.request.user).order_by("username")


class SambaGroupViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows Samba groups to be viewed or edited.
    """

    serializer_class = SambaGroupSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrReadOnly]

    def get_queryset(self):
        # Users can only see Samba groups for their own server connections
        return SambaGroup.objects.filter(server_connection__user=self.request.user).order_by("name")


class SambaShareViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows Samba shares to be viewed or edited.
    """

    serializer_class = SambaShareSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrReadOnly]

    def get_queryset(self):
        # Users can only see Samba shares for their own server connections
        return SambaShare.objects.filter(server_connection__user=self.request.user).order_by("path")


# The SambaServiceViewSet has been replaced by specialized viewsets in viewsets.py:
# - SambaUserViewSet: For user-related operations
# - SambaGroupViewSet: For group-related operations
# - SambaShareViewSet: For share-related operations
# - SambaSystemViewSet: For system-related operations
