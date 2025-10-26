"""
中间件模块
"""
from django.utils.deprecation import MiddlewareMixin
from .models import LoginLog
from .utils import get_client_ip, parse_user_agent
import logging

logger = logging.getLogger('rbac')


class LoginLogMiddleware(MiddlewareMixin):
    """登录日志中间件"""
    
    def process_request(self, request):
        # 只记录登录相关请求（兼容 /api/ 与 /json/ 前缀）
        if request.method == 'POST' and request.path in ('/api/auth/login/', '/json/auth/login/'):
            # 记录登录请求信息到request对象中，供视图使用
            request.login_ip = get_client_ip(request) or ''
            request.login_user_agent = request.META.get('HTTP_USER_AGENT', '') or ''
            browser, os = parse_user_agent(request.login_user_agent)
            request.login_browser = browser
            request.login_os = os
        
        return None

