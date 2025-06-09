import logging
import os
from typing import Optional

from django.http import FileResponse
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .decorators import samba_service_error_handler
from .models import SambaGroup, SambaShare, SambaUser, ServerConnection
from .serializers import SambaGroupSerializer, SambaShareSerializer, SambaUserSerializer
from .services.ubuntu_facade import Ubuntu24SambaService

logger = logging.getLogger(__name__)


class BaseSambaViewSet(viewsets.ViewSet):
    """Base viewset for Samba service operations."""

    def get_service(self, server_connection_id) -> Optional[Ubuntu24SambaService]:
        """
        Get the appropriate Samba service for the server connection.

        Args:
            server_connection_id: The ID of the server connection.

        Returns:
            The Samba service instance, or None if the server connection is not found.
        """
        try:
            server_connection = ServerConnection.objects.get(pk=server_connection_id)

            # Check if the user has permission to access this server connection
            if server_connection.user != self.request.user:
                logger.warning(
                    "User %s attempted to access server connection %s owned by %s",
                    self.request.user.username,
                    server_connection_id,
                    server_connection.user.username,
                )
                return None

            # Create the appropriate service based on the server distribution
            if server_connection.distribution == ServerConnection.UBUNTU_24_04:
                return Ubuntu24SambaService(server_connection)
            else:
                logger.error("Unsupported distribution: %s", server_connection.distribution)
                return None

        except ServerConnection.DoesNotExist:
            logger.error("Server connection not found: %s", server_connection_id)
            return None


class SambaUserViewSet(BaseSambaViewSet):
    """Viewset for Samba user operations."""

    @samba_service_error_handler
    @action(detail=True, methods=["get"])
    def users(self, request, pk=None):
        """
        Get all Samba users for the server connection.

        Args:
            request: The HTTP request.
            pk: The ID of the server connection.

        Returns:
            A response containing the list of Samba users.
        """
        service = self.get_service(pk)
        if not service:
            return Response(
                {"detail": "Server connection not found or access denied"},
                status=status.HTTP_404_NOT_FOUND,
            )

        users = service.get_users()
        serializer = SambaUserSerializer(users, many=True)
        return Response(serializer.data)

    @samba_service_error_handler
    @action(detail=True, methods=["post"])
    def users_create(self, request, pk=None):
        """
        Create a new Samba user.

        Args:
            request: The HTTP request.
            pk: The ID of the server connection.

        Returns:
            A response containing the created Samba user.
        """
        service = self.get_service(pk)
        if not service:
            return Response(
                {"detail": "Server connection not found or access denied"},
                status=status.HTTP_404_NOT_FOUND,
            )

        username = request.data.get("username")
        password = request.data.get("password")
        full_name = request.data.get("full_name")
        description = request.data.get("description")

        if not username or not password:
            return Response(
                {"detail": "Username and password are required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = service.create_user(username, password, full_name, description)
        serializer = SambaUserSerializer(user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @samba_service_error_handler
    @action(detail=True, methods=["get", "put", "delete"], url_path="users/(?P<username>[^/.]+)")
    def user_detail(self, request, pk=None, username=None):
        """
        Get, update, or delete a Samba user.

        Args:
            request: The HTTP request.
            pk: The ID of the server connection.
            username: The username of the Samba user.

        Returns:
            A response containing the Samba user, or a success message if deleted.
        """
        service = self.get_service(pk)
        if not service:
            return Response(
                {"detail": "Server connection not found or access denied"},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Get the user
        try:
            user = SambaUser.objects.get(server_connection_id=pk, username=username)
        except SambaUser.DoesNotExist:
            return Response(
                {"detail": f"User {username} not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Handle the request based on the HTTP method
        if request.method == "GET":
            serializer = SambaUserSerializer(user)
            return Response(serializer.data)

        elif request.method == "PUT":
            password = request.data.get("password")
            full_name = request.data.get("full_name")
            description = request.data.get("description")

            user = service.modify_user(user, password, full_name, description)
            serializer = SambaUserSerializer(user)
            return Response(serializer.data)

        elif request.method == "DELETE":
            service.delete_user(user)
            return Response(
                {"detail": f"User {username} deleted successfully"},
                status=status.HTTP_204_NO_CONTENT,
            )


class SambaGroupViewSet(BaseSambaViewSet):
    """Viewset for Samba group operations."""

    @samba_service_error_handler
    @action(detail=True, methods=["get"])
    def groups(self, request, pk=None):
        """
        Get all Samba groups for the server connection.

        Args:
            request: The HTTP request.
            pk: The ID of the server connection.

        Returns:
            A response containing the list of Samba groups.
        """
        service = self.get_service(pk)
        if not service:
            return Response(
                {"detail": "Server connection not found or access denied"},
                status=status.HTTP_404_NOT_FOUND,
            )

        groups = service.get_groups()
        serializer = SambaGroupSerializer(groups, many=True)
        return Response(serializer.data)

    @samba_service_error_handler
    @action(detail=True, methods=["post"])
    def groups_create(self, request, pk=None):
        """
        Create a new Samba group.

        Args:
            request: The HTTP request.
            pk: The ID of the server connection.

        Returns:
            A response containing the created Samba group.
        """
        service = self.get_service(pk)
        if not service:
            return Response(
                {"detail": "Server connection not found or access denied"},
                status=status.HTTP_404_NOT_FOUND,
            )

        group_name = request.data.get("name")
        description = request.data.get("description")

        if not group_name:
            return Response(
                {"detail": "Group name is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        group = service.create_group(group_name, description)
        serializer = SambaGroupSerializer(group)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @samba_service_error_handler
    @action(detail=True, methods=["get", "put", "delete"], url_path="groups/(?P<group_name>[^/.]+)")
    def group_detail(self, request, pk=None, group_name=None):
        """
        Get, update, or delete a Samba group.

        Args:
            request: The HTTP request.
            pk: The ID of the server connection.
            group_name: The name of the Samba group.

        Returns:
            A response containing the Samba group, or a success message if deleted.
        """
        service = self.get_service(pk)
        if not service:
            return Response(
                {"detail": "Server connection not found or access denied"},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Get the group
        try:
            group = SambaGroup.objects.get(server_connection_id=pk, name=group_name)
        except SambaGroup.DoesNotExist:
            return Response(
                {"detail": f"Group {group_name} not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Handle the request based on the HTTP method
        if request.method == "GET":
            serializer = SambaGroupSerializer(group)
            return Response(serializer.data)

        elif request.method == "PUT":
            description = request.data.get("description")
            members = request.data.get("members", [])

            # Update the group description
            group = service.modify_group(group, description)

            # Update the group members
            current_members = set(group.members.all())
            new_members = set()

            for member_id in members:
                try:
                    user = SambaUser.objects.get(id=member_id, server_connection_id=pk)
                    new_members.add(user)
                except SambaUser.DoesNotExist:
                    return Response(
                        {"detail": f"User with ID {member_id} not found"},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

            # Add new members
            for user in new_members - current_members:
                service.add_user_to_group(user, group)

            # Remove old members
            for user in current_members - new_members:
                service.remove_user_from_group(user, group)

            serializer = SambaGroupSerializer(group)
            return Response(serializer.data)

        elif request.method == "DELETE":
            service.delete_group(group)
            return Response(
                {"detail": f"Group {group_name} deleted successfully"},
                status=status.HTTP_204_NO_CONTENT,
            )


class SambaShareViewSet(BaseSambaViewSet):
    """Viewset for Samba share operations."""

    @samba_service_error_handler
    @action(detail=True, methods=["get"])
    def shares(self, request, pk=None):
        """
        Get all Samba shares for the server connection.

        Args:
            request: The HTTP request.
            pk: The ID of the server connection.

        Returns:
            A response containing the list of Samba shares.
        """
        service = self.get_service(pk)
        if not service:
            return Response(
                {"detail": "Server connection not found or access denied"},
                status=status.HTTP_404_NOT_FOUND,
            )

        shares = service.get_shares()
        serializer = SambaShareSerializer(shares, many=True)
        return Response(serializer.data)

    @samba_service_error_handler
    @action(detail=True, methods=["post"])
    def shares_create(self, request, pk=None):
        """
        Create a new Samba share.

        Args:
            request: The HTTP request.
            pk: The ID of the server connection.

        Returns:
            A response containing the created Samba share.
        """
        service = self.get_service(pk)
        if not service:
            return Response(
                {"detail": "Server connection not found or access denied"},
                status=status.HTTP_404_NOT_FOUND,
            )

        path = request.data.get("path")
        name = request.data.get("name")
        description = request.data.get("description")
        default_permission = request.data.get("default_permission", SambaShare.Permission.READ_ONLY)
        is_public = request.data.get("is_public", False)
        allowed_users_ids = request.data.get("allowed_users", [])
        allowed_groups_ids = request.data.get("allowed_groups", [])
        write_allowed_users_ids = request.data.get("write_allowed_users", [])
        write_allowed_groups_ids = request.data.get("write_allowed_groups", [])
        veto_files = request.data.get("veto_files")
        delete_veto_files = request.data.get("delete_veto_files", False)

        if not path or not name:
            return Response(
                {"detail": "Path and name are required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Get the allowed users and groups
        allowed_users = []
        for user_id in allowed_users_ids:
            try:
                user = SambaUser.objects.get(id=user_id, server_connection_id=pk)
                allowed_users.append(user)
            except SambaUser.DoesNotExist:
                return Response(
                    {"detail": f"User with ID {user_id} not found"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        allowed_groups = []
        for group_id in allowed_groups_ids:
            try:
                group = SambaGroup.objects.get(id=group_id, server_connection_id=pk)
                allowed_groups.append(group)
            except SambaGroup.DoesNotExist:
                return Response(
                    {"detail": f"Group with ID {group_id} not found"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        # Get the allowed users and groups
        write_allowed_users = []
        for write_user_id in write_allowed_users_ids:
            try:
                write_user = SambaUser.objects.get(id=write_user_id, server_connection_id=pk)
                write_allowed_users.append(write_user)
            except SambaUser.DoesNotExist:
                return Response(
                    {"detail": f"User with ID {write_user_id} not found"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        write_allowed_groups = []
        for write_group_id in write_allowed_groups_ids:
            try:
                write_group = SambaGroup.objects.get(id=write_group_id, server_connection_id=pk)
                write_allowed_groups.append(write_group)
            except SambaGroup.DoesNotExist:
                return Response(
                    {"detail": f"Group with ID {write_group_id} not found"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        share = service.create_share(
            path,
            name,
            description,
            default_permission,
            is_public,
            allowed_users,
            allowed_groups,
            write_allowed_users,
            write_allowed_groups,
            veto_files,
            delete_veto_files,
        )
        serializer = SambaShareSerializer(share)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @samba_service_error_handler
    @action(detail=True, methods=["get", "put", "delete"], url_path="shares/(?P<share_id>\d+)")
    def share_detail(self, request, pk=None, share_id=None):
        """
        Get, update, or delete a Samba share by its ID.

        Args:
            request: The HTTP request.
            pk: The ID of the server connection.
            share_id: The ID of the Samba share.

        Returns:
            A response containing the Samba share, or a success message if deleted.
        """
        service = self.get_service(pk)
        if not service:
            return Response(
                {"detail": "Server connection not found or access denied"},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Get the share by ID
        try:
            share = SambaShare.objects.get(id=share_id, server_connection_id=pk)
        except SambaShare.DoesNotExist:
            return Response(
                {"detail": f"Share with ID {share_id} not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Handle the request based on the HTTP method
        if request.method == "GET":
            # Get share details
            details = service.get_directory_details(share)
            return Response(details)

        elif request.method == "PUT":
            description = request.data.get("description")
            default_permission = request.data.get("default_permission")
            is_public = request.data.get("is_public")
            allowed_users_ids = request.data.get("allowed_users")
            allowed_groups_ids = request.data.get("allowed_groups")
            write_allowed_users_ids = request.data.get("write_allowed_users")
            write_allowed_groups_ids = request.data.get("write_allowed_groups")
            veto_files = request.data.get("veto_files")
            delete_veto_files = request.data.get("delete_veto_files")

            # Get the allowed users and groups if provided
            allowed_users = None
            if allowed_users_ids is not None:
                allowed_users = []
                for user_id in allowed_users_ids:
                    try:
                        user = SambaUser.objects.get(id=user_id, server_connection_id=pk)
                        allowed_users.append(user)
                    except SambaUser.DoesNotExist:
                        return Response(
                            {"detail": f"User with ID {user_id} not found"},
                            status=status.HTTP_400_BAD_REQUEST,
                        )

            allowed_groups = None
            if allowed_groups_ids is not None:
                allowed_groups = []
                for group_id in allowed_groups_ids:
                    try:
                        group = SambaGroup.objects.get(id=group_id, server_connection_id=pk)
                        allowed_groups.append(group)
                    except SambaGroup.DoesNotExist:
                        return Response(
                            {"detail": f"Group with ID {group_id} not found"},
                            status=status.HTTP_400_BAD_REQUEST,
                        )

            # Get the write allowed users and groups if provided
            write_allowed_users = None
            if write_allowed_users_ids is not None:
                write_allowed_users = []
                for user_id in write_allowed_users_ids:
                    try:
                        user = SambaUser.objects.get(id=user_id, server_connection_id=pk)
                        write_allowed_users.append(user)
                    except SambaUser.DoesNotExist:
                        return Response(
                            {"detail": f"User with ID {user_id} not found"},
                            status=status.HTTP_400_BAD_REQUEST,
                        )

            write_allowed_groups = None
            if write_allowed_groups_ids is not None:
                write_allowed_groups = []
                for group_id in write_allowed_groups_ids:
                    try:
                        group = SambaGroup.objects.get(id=group_id, server_connection_id=pk)
                        write_allowed_groups.append(group)
                    except SambaGroup.DoesNotExist:
                        return Response(
                            {"detail": f"Group with ID {group_id} not found"},
                            status=status.HTTP_400_BAD_REQUEST,
                        )

            share = service.modify_directory(
                share,
                description,
                default_permission,
                is_public,
                allowed_users,
                allowed_groups,
                write_allowed_users,
                write_allowed_groups,
                veto_files,
                delete_veto_files,
            )
            serializer = SambaShareSerializer(share)
            return Response(serializer.data)

        elif request.method == "DELETE":
            service.delete_directory(share)
            return Response(
                {"detail": f"Share {share.path} deleted successfully"},
                status=status.HTTP_204_NO_CONTENT,
            )

    @samba_service_error_handler
    @action(detail=True, methods=["get"], url_path="shares/(?P<share_id>\d+)/file-tree")
    def share_file_tree(self, request, pk=None, share_id=None):
        """
        Get the file tree of a Samba share.

        Args:
            request: The HTTP request.
            pk: The ID of the server connection.
            share_id: The ID of the Samba share.

        Returns:
            A response containing the file tree of the share.
        """
        service = self.get_service(pk)
        if not service:
            return Response(
                {"detail": "Server connection not found or access denied"},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            share = SambaShare.objects.get(id=share_id, server_connection_id=pk)
        except SambaShare.DoesNotExist:
            return Response(
                {"detail": f"Share with ID {share_id} not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        file_tree = service.get_file_tree(share)
        return Response({"file_tree": file_tree})

    @samba_service_error_handler
    @action(detail=True, methods=["get"], url_path="shares/(?P<share_id>\d+)/download-zip")
    def download_share_zip(self, request, pk=None, share_id=None):
        """
        Download a zip archive of a Samba share, excluding hidden files.

        Args:
            request: The HTTP request.
            pk: The ID of the server connection.
            share_id: The ID of the Samba share.

        Returns:
            A FileResponse containing the zip archive of the share.
        """
        service = self.get_service(pk)
        if not service:
            return Response(
                {"detail": "Server connection not found or access denied"},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            share = SambaShare.objects.get(id=share_id, server_connection_id=pk)
        except SambaShare.DoesNotExist:
            return Response(
                {"detail": f"Share with ID {share_id} not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            # Create the zip archive
            zip_file_path = service.create_share_zip(share)

            # Open the file for reading
            zip_file = open(zip_file_path, "rb")

            # Create a FileResponse with the zip file
            response = FileResponse(
                zip_file, content_type="application/zip", as_attachment=True, filename=f"{share.name}.zip"
            )

            # Set up cleanup of the temporary file after the response is sent
            # This is done by setting the file to be deleted when it's closed
            response._resource_closers.append(lambda: os.unlink(zip_file_path))

            return response

        except Exception as e:
            logger.exception("Error downloading share zip: %s", str(e))
            return Response(
                {"detail": f"Error downloading share zip: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class SambaSystemViewSet(BaseSambaViewSet):
    """Viewset for Samba system operations."""

    @samba_service_error_handler
    @action(detail=True, methods=["get"])
    def service_status(self, request, pk=None):
        """
        Get the status of the Samba service.

        Args:
            request: The HTTP request.
            pk: The ID of the server connection.

        Returns:
            A response containing the service status.
        """
        service = self.get_service(pk)
        if not service:
            return Response(
                {"detail": "Server connection not found or access denied"},
                status=status.HTTP_404_NOT_FOUND,
            )

        status_info = service.get_service_status()
        return Response(status_info)

    @samba_service_error_handler
    @action(detail=True, methods=["get"])
    def connected_sessions(self, request, pk=None):
        """
        Get all connected Samba sessions.

        Args:
            request: The HTTP request.
            pk: The ID of the server connection.

        Returns:
            A response containing the list of connected sessions.
        """
        service = self.get_service(pk)
        if not service:
            return Response(
                {"detail": "Server connection not found or access denied"},
                status=status.HTTP_404_NOT_FOUND,
            )

        sessions = service.get_connected_sessions()
        return Response(sessions)

    @samba_service_error_handler
    @action(detail=True, methods=["get"])
    def resource_usage(self, request, pk=None):
        """
        Get resource usage information.

        Args:
            request: The HTTP request.
            pk: The ID of the server connection.

        Returns:
            A response containing resource usage information.
        """
        service = self.get_service(pk)
        if not service:
            return Response(
                {"detail": "Server connection not found or access denied"},
                status=status.HTTP_404_NOT_FOUND,
            )

        usage = service.get_resource_usage()
        return Response(usage)

    @samba_service_error_handler
    @action(detail=True, methods=["get"])
    def logs(self, request, pk=None):
        """
        Get Samba service logs.

        Args:
            request: The HTTP request.
            pk: The ID of the server connection.

        Returns:
            A response containing the logs.
        """
        service = self.get_service(pk)
        if not service:
            return Response(
                {"detail": "Server connection not found or access denied"},
                status=status.HTTP_404_NOT_FOUND,
            )

        lines = request.query_params.get("lines", 100)
        service_name = request.query_params.get("service", "smbd")

        try:
            lines = int(lines)
        except ValueError:
            return Response(
                {"detail": "Lines parameter must be an integer"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        logs = service.get_logs(lines, service_name)
        return Response(logs)

    @samba_service_error_handler
    @action(detail=True, methods=["get"])
    def samba_config(self, request, pk=None):
        """
        Get the Samba configuration file content.

        Args:
            request: The HTTP request.
            pk: The ID of the server connection.

        Returns:
            A response containing the Samba configuration file content.
        """
        service = self.get_service(pk)
        if not service:
            return Response(
                {"detail": "Server connection not found or access denied"},
                status=status.HTTP_404_NOT_FOUND,
            )

        config = service.get_samba_config()
        return Response({"config": config})
