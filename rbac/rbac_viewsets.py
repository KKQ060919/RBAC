from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from .permissions import HasPermission


class RBACActionPermissionMixin:
    """Mixin to map DRF actions to permission codes for HasPermission checks."""
    action_permission_map = None  # subclasses can define a dict mapping actions to permission codes

    def get_permissions(self):
        action = getattr(self, 'action', None)
        mapping = getattr(self, 'action_permission_map', None)
        if isinstance(mapping, dict):
            self.permission_code = mapping.get(action)
        return super().get_permissions()


class RBACModelViewSet(RBACActionPermissionMixin, viewsets.ModelViewSet):
    """ModelViewSet with RBAC permission mapping enabled by default."""
    permission_classes = [IsAuthenticated, HasPermission]



