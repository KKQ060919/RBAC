"""
JWT认证类
"""
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from .utils import decode_jwt_token
from .models import User


class JWTAuthentication(BaseAuthentication):
    """JWT认证"""
    
    def authenticate(self, request):
        # 从header中获取token
        token = request.META.get('HTTP_RBAC_TOKEN') or request.META.get('HTTP_AUTHORIZATION')
        
        if not token:
            return None
        
        # 移除 Bearer 前缀
        if token.startswith('Bearer '):
            token = token[7:]
        
        # 解析token
        payload = decode_jwt_token(token)
        if not payload:
            raise AuthenticationFailed('Token无效或已过期')
        
        # 获取用户
        try:
            user = User.objects.get(id=payload['user_id'])
        except User.DoesNotExist:
            raise AuthenticationFailed('用户不存在')
        
        if user.status == 0:
            raise AuthenticationFailed('用户已被禁用')
        
        return (user, token)

