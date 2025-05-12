from django.contrib.auth.models import User
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import SambaGroup, SambaShare, SambaUser, ServerConnection
from .serializers import (
    SambaGroupSerializer,
    SambaShareSerializer,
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


class SambaShareViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows Samba shares to be viewed or edited.
    """

    serializer_class = SambaShareSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrReadOnly]

    def get_queryset(self):
        # Users can only see Samba shares for their own server connections
        return SambaShare.objects.filter(server_connection__user=self.request.user).order_by("path")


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

    @action(detail=True, methods=["get", "post"])
    def users(self, request, pk=None):
        """
        Get all Samba users on the server or create a new user.

        Methods:
            GET: Get all Samba users
            POST: Create a new Samba user
        """
        service = self.get_service(pk)
        if not service:
            return Response({"error": "Server connection not found"}, status=status.HTTP_404_NOT_FOUND)

        try:
            with service:  # Use context manager to handle connection
                if request.method == "GET":
                    users = service.get_users()
                    return Response([SambaUserSerializer(user).data for user in users])
                elif request.method == "POST":
                    # Create a new user
                    username = request.data.get("username")
                    password = request.data.get("password")
                    full_name = request.data.get("full_name")
                    description = request.data.get("description")

                    if not username or not password:
                        return Response(
                            {"error": "Username and password are required"}, status=status.HTTP_400_BAD_REQUEST
                        )

                    user = service.create_user(
                        username=username, password=password, full_name=full_name, description=description
                    )
                    return Response(SambaUserSerializer(user).data, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=["get", "put", "delete"], url_path="users/(?P<username>[^/.]+)")
    def user_detail(self, request, pk=None, username=None):
        """
        Get, update, or delete a specific Samba user.

        Methods:
            GET: Get user details
            PUT: Update user
            DELETE: Delete user
        """
        service = self.get_service(pk)
        if not service:
            return Response({"error": "Server connection not found"}, status=status.HTTP_404_NOT_FOUND)

        try:
            with service:  # Use context manager to handle connection
                # Find the user
                users = service.get_users()
                user = next((u for u in users if u.username == username), None)

                if not user:
                    return Response({"error": f"User '{username}' not found"}, status=status.HTTP_404_NOT_FOUND)

                if request.method == "GET":
                    return Response(SambaUserSerializer(user).data)

                elif request.method == "PUT":
                    # Update the user
                    password = request.data.get("password")
                    full_name = request.data.get("full_name")
                    description = request.data.get("description")

                    updated_user = service.modify_user(
                        user=user, password=password, full_name=full_name, description=description
                    )
                    return Response(SambaUserSerializer(updated_user).data)

                elif request.method == "DELETE":
                    # Delete the user
                    service.delete_user(user)
                    return Response(status=status.HTTP_204_NO_CONTENT)

        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=["get", "post"])
    def groups(self, request, pk=None):
        """
        Get all Samba groups on the server or create a new group.

        Methods:
            GET: Get all Samba groups
            POST: Create a new Samba group
        """
        service = self.get_service(pk)
        if not service:
            return Response({"error": "Server connection not found"}, status=status.HTTP_404_NOT_FOUND)

        try:
            with service:  # Use context manager to handle connection
                if request.method == "GET":
                    groups = service.get_groups()
                    return Response([SambaGroupSerializer(group).data for group in groups])
                elif request.method == "POST":
                    # Create a new group
                    name = request.data.get("name")
                    description = request.data.get("description")
                    members = request.data.get("members", [])

                    if not name:
                        return Response({"error": "Group name is required"}, status=status.HTTP_400_BAD_REQUEST)

                    group = service.create_group(group_name=name, description=description)

                    # Add members to the group if provided
                    if members:
                        users = service.get_users()
                        for user_id in members:
                            user = next((u for u in users if u.id == user_id), None)
                            if user:
                                service.add_user_to_group(user, group)

                    return Response(SambaGroupSerializer(group).data, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=["get", "put", "delete"], url_path="groups/(?P<group_name>[^/.]+)")
    def group_detail(self, request, pk=None, group_name=None):
        """
        Get, update, or delete a specific Samba group.

        Methods:
            GET: Get group details
            PUT: Update group
            DELETE: Delete group
        """
        service = self.get_service(pk)
        if not service:
            return Response({"error": "Server connection not found"}, status=status.HTTP_404_NOT_FOUND)

        try:
            with service:  # Use context manager to handle connection
                # Find the group
                groups = service.get_groups()
                group = next((g for g in groups if g.name == group_name), None)

                if not group:
                    return Response({"error": f"Group '{group_name}' not found"}, status=status.HTTP_404_NOT_FOUND)

                if request.method == "GET":
                    return Response(SambaGroupSerializer(group).data)

                elif request.method == "PUT":
                    # Update the group
                    description = request.data.get("description")
                    members = request.data.get("members")

                    # Update description if provided
                    if description is not None:
                        group = service.modify_group(group=group, description=description)

                    # Update members if provided
                    if members is not None:
                        # Get current members
                        current_members = set(member.id for member in group.members.all())
                        new_members = set(members)

                        # Get all users
                        users = service.get_users()

                        # Add new members
                        for user_id in new_members - current_members:
                            user = next((u for u in users if u.id == user_id), None)
                            if user:
                                service.add_user_to_group(user, group)

                        # Remove members that are no longer in the list
                        for user_id in current_members - new_members:
                            user = next((u for u in users if u.id == user_id), None)
                            if user:
                                service.remove_user_from_group(user, group)

                    return Response(SambaGroupSerializer(group).data)

                elif request.method == "DELETE":
                    # Delete the group
                    service.delete_group(group)
                    return Response(status=status.HTTP_204_NO_CONTENT)

        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=["get", "post"])
    def shares(self, request, pk=None):
        """
        Get all Samba shares on the server or create a new share.

        Methods:
            GET: Get all Samba shares
            POST: Create a new Samba share
        """
        service = self.get_service(pk)
        if not service:
            return Response({"error": "Server connection not found"}, status=status.HTTP_404_NOT_FOUND)

        try:
            with service:  # Use context manager to handle connection
                if request.method == "GET":
                    shares = service.get_shares()
                    return Response([SambaShareSerializer(share).data for share in shares])
                elif request.method == "POST":
                    # Create a new share
                    path = request.data.get("path")
                    name = request.data.get("name")
                    description = request.data.get("description")
                    default_permission = request.data.get("default_permission", SambaShare.READ_ONLY)
                    is_public = request.data.get("is_public", False)
                    allowed_users = request.data.get("allowed_users", [])
                    allowed_groups = request.data.get("allowed_groups", [])

                    if not path or not name:
                        return Response({"error": "Path and name are required"}, status=status.HTTP_400_BAD_REQUEST)

                    # Get user and group objects if provided
                    users_objects = []
                    if allowed_users:
                        all_users = service.get_users()
                        users_objects = [u for u in all_users if u.id in allowed_users]

                    groups_objects = []
                    if allowed_groups:
                        all_groups = service.get_groups()
                        groups_objects = [g for g in all_groups if g.id in allowed_groups]

                    share = service.create_share(
                        path=path,
                        name=name,
                        description=description,
                        default_permission=default_permission,
                        is_public=is_public,
                        allowed_users=users_objects,
                        allowed_groups=groups_objects,
                    )
                    return Response(SambaShareSerializer(share).data, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=["get", "put", "delete"], url_path="shares/(?P<share_path>.+)")
    def share_detail(self, request, pk=None, share_path=None):
        """
        Get, update, or delete a specific Samba share.

        Methods:
            GET: Get share details
            PUT: Update share
            DELETE: Delete share
        """
        service = self.get_service(pk)
        if not service:
            return Response({"error": "Server connection not found"}, status=status.HTTP_404_NOT_FOUND)

        try:
            with service:  # Use context manager to handle connection
                # Find the share
                shares = service.get_shares()
                share = next((s for s in shares if s.path == share_path), None)

                if not share:
                    return Response({"error": f"Share '{share_path}' not found"}, status=status.HTTP_404_NOT_FOUND)

                if request.method == "GET":
                    return Response(SambaShareSerializer(share).data)

                elif request.method == "PUT":
                    # Update the share
                    description = request.data.get("description")
                    default_permission = request.data.get("default_permission")
                    is_public = request.data.get("is_public")
                    allowed_users = request.data.get("allowed_users")
                    allowed_groups = request.data.get("allowed_groups")

                    # Get user and group objects if provided
                    users_objects = None
                    if allowed_users is not None:
                        all_users = service.get_users()
                        users_objects = [u for u in all_users if u.id in allowed_users]

                    groups_objects = None
                    if allowed_groups is not None:
                        all_groups = service.get_groups()
                        groups_objects = [g for g in all_groups if g.id in allowed_groups]

                    updated_share = service.modify_directory(
                        share=share,
                        description=description,
                        default_permission=default_permission,
                        is_public=is_public,
                        allowed_users=users_objects,
                        allowed_groups=groups_objects,
                    )
                    return Response(SambaShareSerializer(updated_share).data)

                elif request.method == "DELETE":
                    # Delete the share
                    service.delete_directory(share)
                    return Response(status=status.HTTP_204_NO_CONTENT)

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
