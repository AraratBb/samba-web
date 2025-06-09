from django.contrib import admin

from .models import SambaGroup, SambaShare, SambaUser, ServerConnection

# Register your models here.


@admin.register(ServerConnection)
class ServerConnectionAdmin(admin.ModelAdmin):
    list_display = ("name", "host", "username", "user", "use_ssh_key", "created_at", "updated_at")
    list_filter = ("use_ssh_key", "user")
    search_fields = ("name", "host", "username", "user__username")
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (
        (None, {"fields": ("user", "name", "host", "username")}),
        (
            "Authentication",
            {
                "fields": ("password", "use_ssh_key", "ssh_key"),
                "classes": ("collapse",),
            },
        ),
        (
            "Timestamps",
            {
                "fields": ("created_at", "updated_at"),
                "classes": ("collapse",),
            },
        ),
    )


@admin.register(SambaUser)
class SambaUserAdmin(admin.ModelAdmin):
    list_display = ("username", "server_connection", "full_name", "created_at", "updated_at")
    list_filter = ("server_connection",)
    search_fields = ("username", "full_name", "server_connection__name")
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (
        (None, {"fields": ("server_connection", "username", "password", "full_name")}),
        (
            "Additional Information",
            {
                "fields": ("description",),
                "classes": ("collapse",),
            },
        ),
        (
            "Timestamps",
            {
                "fields": ("created_at", "updated_at"),
                "classes": ("collapse",),
            },
        ),
    )


@admin.register(SambaGroup)
class SambaGroupAdmin(admin.ModelAdmin):
    list_display = ("name", "server_connection", "created_at", "updated_at")
    list_filter = ("server_connection",)
    search_fields = ("name", "server_connection__name")
    readonly_fields = ("created_at", "updated_at")
    filter_horizontal = ("members",)
    fieldsets = (
        (None, {"fields": ("server_connection", "name", "description")}),
        (
            "Members",
            {
                "fields": ("members",),
            },
        ),
        (
            "Timestamps",
            {
                "fields": ("created_at", "updated_at"),
                "classes": ("collapse",),
            },
        ),
    )


@admin.register(SambaShare)
class SambaShareAdmin(admin.ModelAdmin):
    list_display = ("name", "path", "server_connection", "default_permission", "is_public", "created_at", "updated_at")
    list_filter = ("server_connection", "default_permission", "is_public")
    search_fields = ("name", "path", "server_connection__name")
    readonly_fields = ("created_at", "updated_at")
    filter_horizontal = ("allowed_users", "allowed_groups")
    fieldsets = (
        (None, {"fields": ("server_connection", "name", "path", "description")}),
        (
            "Permissions",
            {
                "fields": ("default_permission", "is_public", "veto_files", "delete_veto_files"),
            },
        ),
        (
            "Access Control",
            {
                "fields": ("allowed_users", "allowed_groups"),
                "classes": ("collapse",),
            },
        ),
        (
            "Timestamps",
            {
                "fields": ("created_at", "updated_at"),
                "classes": ("collapse",),
            },
        ),
    )
