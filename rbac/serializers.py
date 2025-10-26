"""
序列化器模块
"""
from rest_framework import serializers
from .models import User, Role, Permission, Menu, LoginLog, OperationLog
from django.contrib.auth.hashers import make_password


class UserSerializer(serializers.ModelSerializer):
    """用户序列化器"""
    role_names = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = ['id', 'username', 'name', 'email', 'phone', 'avatar', 'status', 
                  'is_staff', 'is_superuser', 'roles', 'role_names', 
                  'create_time', 'update_time', 'last_login_time']
        read_only_fields = ['id', 'create_time', 'update_time']
        extra_kwargs = {
            'password': {'write_only': True}
        }
    
    def get_role_names(self, obj):
        """获取角色名称列表"""
        return [role.name for role in obj.roles.all()]
    
    def create(self, validated_data):
        """创建用户"""
        roles = validated_data.pop('roles', [])
        password = validated_data.pop('password', '123456')
        user = User.objects.create(**validated_data)
        user.set_password(password)
        user.save()
        user.roles.set(roles)
        return user
    
    def update(self, instance, validated_data):
        """更新用户"""
        roles = validated_data.pop('roles', None)
        password = validated_data.pop('password', None)
        
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        
        if password:
            instance.set_password(password)
        
        instance.save()
        
        if roles is not None:
            instance.roles.set(roles)
        
        return instance


class UserSimpleSerializer(serializers.ModelSerializer):
    """用户简单序列化器（用于列表等场景）"""
    
    class Meta:
        model = User
        fields = ['id', 'username', 'name', 'email', 'phone', 'avatar', 'status']


class RoleSerializer(serializers.ModelSerializer):
    """角色序列化器"""
    permission_names = serializers.SerializerMethodField()
    
    class Meta:
        model = Role
        fields = ['id', 'name', 'code', 'description', 'status', 'permissions', 
                  'permission_names', 'create_time', 'update_time']
        read_only_fields = ['id', 'create_time', 'update_time']
    
    def get_permission_names(self, obj):
        """获取权限名称列表"""
        return [perm.name for perm in obj.permissions.all()]

    def create(self, validated_data):
        """创建角色并设置权限关系"""
        permissions = validated_data.pop('permissions', [])
        role = Role.objects.create(**validated_data)
        if permissions is not None:
            role.permissions.set(permissions)
        return role

    def update(self, instance, validated_data):
        """更新角色并同步权限关系"""
        permissions = validated_data.pop('permissions', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if permissions is not None:
            instance.permissions.set(permissions)
        return instance


class PermissionSerializer(serializers.ModelSerializer):
    """权限序列化器"""
    
    class Meta:
        model = Permission
        fields = ['id', 'name', 'code', 'type', 'parent_id', 'sort', 'status', 
                  'create_time', 'update_time']
        read_only_fields = ['id', 'create_time', 'update_time']


class MenuSerializer(serializers.ModelSerializer):
    """菜单序列化器"""
    children = serializers.SerializerMethodField()
    
    class Meta:
        model = Menu
        fields = ['id', 'title', 'icon', 'href', 'permission_code', 'parent_id', 'sort', 'status', 
                  'children', 'create_time', 'update_time']
        read_only_fields = ['id', 'create_time', 'update_time']
    
    def get_children(self, obj):
        """获取子菜单（递归）"""
        if hasattr(obj, '_children'):
            return MenuSerializer(obj._children, many=True).data
        return []


class LoginLogSerializer(serializers.ModelSerializer):
    """登录日志序列化器"""
    name = serializers.SerializerMethodField()
    
    class Meta:
        model = LoginLog
        fields = ['id', 'user', 'username', 'name', 'ip', 'user_agent', 'browser', 'os', 
                  'status', 'login_time']
        read_only_fields = ['id', 'login_time']

    def get_name(self, obj):
        user = getattr(obj, 'user', None)
        return getattr(user, 'name', '') if user else ''


class OperationLogSerializer(serializers.ModelSerializer):
    """操作日志序列化器"""
    
    class Meta:
        model = OperationLog
        fields = ['id', 'user', 'username', 'action', 'module', 'method', 'path', 
                  'ip', 'user_agent', 'create_time']
        read_only_fields = ['id', 'create_time']


class LoginSerializer(serializers.Serializer):
    """登录序列化器"""
    username = serializers.CharField(required=True, max_length=50)
    password = serializers.CharField(required=True, max_length=128)


class PasswordChangeSerializer(serializers.Serializer):
    """修改密码序列化器"""
    old_password = serializers.CharField(required=True, max_length=128)
    new_password = serializers.CharField(required=True, max_length=128)
    confirm_password = serializers.CharField(required=True, max_length=128)
    
    def validate(self, data):
        if data['new_password'] != data['confirm_password']:
            raise serializers.ValidationError('两次输入的密码不一致')
        return data

