from django.contrib.auth.models import User
from rest_framework import serializers

from .models import SambaGroup, SambaShare, SambaUser, ServerConnection


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "email", "first_name", "last_name"]
        read_only_fields = ["id"]


class ServerConnectionSerializer(serializers.ModelSerializer):
    user = serializers.PrimaryKeyRelatedField(read_only=True, default=serializers.CurrentUserDefault())

    class Meta:
        model = ServerConnection
        fields = [
            "id",
            "user",
            "name",
            "host",
            "username",
            "password",
            "use_ssh_key",
            "ssh_key",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]
        extra_kwargs = {"password": {"write_only": True}, "ssh_key": {"write_only": True}}

    def create(self, validated_data):
        # Set the user to the current user
        validated_data["user"] = self.context["request"].user
        return super().create(validated_data)


class SambaUserSerializer(serializers.ModelSerializer):
    server_connection_name = serializers.ReadOnlyField(source="server_connection.name")

    class Meta:
        model = SambaUser
        fields = [
            "id",
            "server_connection",
            "server_connection_name",
            "username",
            "password",
            "full_name",
            "description",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]
        extra_kwargs = {"password": {"write_only": True}}


class SambaGroupSerializer(serializers.ModelSerializer):
    server_connection_name = serializers.ReadOnlyField(source="server_connection.name")
    members = serializers.PrimaryKeyRelatedField(many=True, queryset=SambaUser.objects.all(), required=False)
    member_usernames = serializers.SerializerMethodField()

    def get_member_usernames(self, obj):
        return [member.username for member in obj.members.all()]

    class Meta:
        model = SambaGroup
        fields = [
            "id",
            "server_connection",
            "server_connection_name",
            "name",
            "description",
            "members",
            "member_usernames",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class SambaShareSerializer(serializers.ModelSerializer):
    server_connection_name = serializers.ReadOnlyField(source="server_connection.name")
    allowed_users = serializers.PrimaryKeyRelatedField(many=True, queryset=SambaUser.objects.all(), required=False)
    allowed_groups = serializers.PrimaryKeyRelatedField(many=True, queryset=SambaGroup.objects.all(), required=False)
    write_allowed_users = serializers.PrimaryKeyRelatedField(
        many=True, queryset=SambaUser.objects.all(), required=False
    )
    write_allowed_groups = serializers.PrimaryKeyRelatedField(
        many=True, queryset=SambaGroup.objects.all(), required=False
    )

    class Meta:
        model = SambaShare
        fields = [
            "id",
            "server_connection",
            "server_connection_name",
            "path",
            "name",
            "description",
            "default_permission",
            "is_public",
            "allowed_users",
            "allowed_groups",
            "write_allowed_users",
            "write_allowed_groups",
            "veto_files",
            "delete_veto_files",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]
