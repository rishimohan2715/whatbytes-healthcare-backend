from rest_framework.permissions import BasePermission


class IsOwner(BasePermission):
    """Only the user who created an object may retrieve/update/delete it.
    Used on Patient detail views, since the spec scopes patients to
    whoever created them.
    """

    def has_object_permission(self, request, view, obj):
        return obj.created_by_id == request.user.id
