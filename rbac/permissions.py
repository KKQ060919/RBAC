"""
权限验证类
"""
from rest_framework.permissions import BasePermission


class IsAdminUser(BasePermission):
    """管理员权限"""
    
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.is_staff


class IsSuperUser(BasePermission):
    """超级管理员权限"""
    
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.is_superuser


class HasPermission(BasePermission):
    """自定义权限验证"""
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        # 超级管理员拥有所有权限
        if request.user.is_superuser:
            return True
        
        # 获取视图所需的权限代码
        permission_code = getattr(view, 'permission_code', None)
        if not permission_code:
            return True
        
        # 检查用户是否拥有该权限
        user_permissions = request.user.roles.filter(
            status=1
        ).values_list('permissions__code', flat=True)
        
        return permission_code in user_permissions

