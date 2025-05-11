from django.contrib.auth.models import User
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import SambaDirectory, SambaGroup, SambaUser, ServerConnection
from .serializers import (
    SambaDirectorySerializer,
    SambaGroupSerializer,
    SambaUserSerializer,
    ServerConnectionSerializer,
    UserSerializer,
)
from .services.ubuntu import Ubuntu24SambaService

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


class SambaDirectoryViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows Samba directories to be viewed or edited.
    """

    serializer_class = SambaDirectorySerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrReadOnly]

    def get_queryset(self):
        # Users can only see Samba directories for their own server connections
        return SambaDirectory.objects.filter(server_connection__user=self.request.user).order_by("path")


class SambaServiceViewSet(viewsets.ViewSet):
    """
    API endpoint that provides access to SambaService functionality.
    The specific service class is determined by the server connection's distribution.
    """

    permission_classes = [permissions.IsAuthenticated]

    def get_service(self, server_connection_id):
        """Helper method to get the appropriate SambaService instance for a server connection."""
        try:
            server_connection = ServerConnection.objects.get(id=server_connection_id, user=self.request.user)

            # Determine which service class to use based on the distribution
            if server_connection.distribution == ServerConnection.UBUNTU_24_04:
                return Ubuntu24SambaService(server_connection)
            else:
                # Default to Ubuntu24SambaService for now
                return Ubuntu24SambaService(server_connection)
        except ServerConnection.DoesNotExist:
            return None

    @action(detail=True, methods=["get"])
    def service_status(self, request, pk=None):
        """Get the status of the Samba service."""
        service = self.get_service(pk)
        if not service:
            return Response({"error": "Server connection not found"}, status=status.HTTP_404_NOT_FOUND)

        try:
            with service:  # Use context manager to handle connection
                status_data = service.get_service_status()
            return Response(status_data)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=["get"])
    def users(self, request, pk=None):
        """Get all Samba users on the server."""
        service = self.get_service(pk)
        if not service:
            return Response({"error": "Server connection not found"}, status=status.HTTP_404_NOT_FOUND)

        try:
            with service:  # Use context manager to handle connection
                users = service.get_users()
            return Response(users)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=["get"])
    def groups(self, request, pk=None):
        """Get all Samba groups on the server."""
        service = self.get_service(pk)
        if not service:
            return Response({"error": "Server connection not found"}, status=status.HTTP_404_NOT_FOUND)

        try:
            with service:  # Use context manager to handle connection
                groups = service.get_groups()
            return Response(groups)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=["get"])
    def directories(self, request, pk=None):
        """Get all Samba directories on the server."""
        service = self.get_service(pk)
        if not service:
            return Response({"error": "Server connection not found"}, status=status.HTTP_404_NOT_FOUND)

        try:
            with service:  # Use context manager to handle connection
                directories = service.get_directories()
            return Response(directories)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=["get"])
    def connected_sessions(self, request, pk=None):
        """Get all connected sessions on the server."""
        service = self.get_service(pk)
        if not service:
            return Response({"error": "Server connection not found"}, status=status.HTTP_404_NOT_FOUND)

        try:
            with service:  # Use context manager to handle connection
                sessions = service.get_connected_sessions()
            return Response(sessions)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=["get"])
    def resource_usage(self, request, pk=None):
        """Get resource usage information for the server."""
        service = self.get_service(pk)
        if not service:
            return Response({"error": "Server connection not found"}, status=status.HTTP_404_NOT_FOUND)

        try:
            with service:  # Use context manager to handle connection
                usage = service.get_resource_usage()
            return Response(usage)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=["get"])
    def logs(self, request, pk=None):
        """Get Samba logs from the server."""
        service = self.get_service(pk)
        if not service:
            return Response({"error": "Server connection not found"}, status=status.HTTP_404_NOT_FOUND)

        lines = request.query_params.get("lines", 100)
        service_name = request.query_params.get("service", "smbd")

        try:
            with service:  # Use context manager to handle connection
                logs = service.get_logs(lines=int(lines), service=service_name)
            return Response(logs)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
