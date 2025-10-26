"""
工具函数模块
"""
import jwt
import datetime
from django.conf import settings
from rest_framework.response import Response
from rest_framework import status
import logging

logger = logging.getLogger('rbac')


def create_jwt_token(user):
    """生成JWT Token"""
    payload = {
        'user_id': user.id,
        'username': user.username,
        'exp': datetime.datetime.utcnow() + datetime.timedelta(seconds=settings.JWT_SETTINGS['EXPIRATION_DELTA']),
        'iat': datetime.datetime.utcnow()
    }
    token = jwt.encode(payload, settings.JWT_SETTINGS['SECRET_KEY'], algorithm=settings.JWT_SETTINGS['ALGORITHM'])
    return token


def decode_jwt_token(token):
    """解析JWT Token"""
    try:
        payload = jwt.decode(token, settings.JWT_SETTINGS['SECRET_KEY'], algorithms=[settings.JWT_SETTINGS['ALGORITHM']])
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


def custom_exception_handler(exc, context):
    """自定义异常处理"""
    # 延迟导入避免循环依赖
    from rest_framework.views import exception_handler
    
    response = exception_handler(exc, context)
    
    if response is not None:
        custom_response_data = {
            'code': response.status_code,
            'msg': str(exc),
            'data': None
        }
        response.data = custom_response_data
        
    return response


def get_client_ip(request):
    """获取客户端IP"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def parse_user_agent(user_agent):
    """解析User Agent"""
    browser = 'Unknown'
    os = 'Unknown'
    
    # 简单的浏览器解析
    if 'Chrome' in user_agent:
        browser = 'Chrome'
    elif 'Firefox' in user_agent:
        browser = 'Firefox'
    elif 'Safari' in user_agent:
        browser = 'Safari'
    elif 'Edge' in user_agent:
        browser = 'Edge'
    elif 'MSIE' in user_agent or 'Trident' in user_agent:
        browser = 'IE'
    
    # 简单的操作系统解析
    if 'Windows' in user_agent:
        os = 'Windows'
    elif 'Mac OS' in user_agent:
        os = 'macOS'
    elif 'Linux' in user_agent:
        os = 'Linux'
    elif 'Android' in user_agent:
        os = 'Android'
    elif 'iOS' in user_agent:
        os = 'iOS'
    
    return browser, os


def success_response(data=None, msg='操作成功', code=0):
    """成功响应"""
    return Response({
        'code': code,
        'msg': msg,
        'data': data
    })


def error_response(msg='操作失败', code=1, status_code=status.HTTP_400_BAD_REQUEST):
    """错误响应"""
    return Response({
        'code': code,
        'msg': msg,
        'data': None
    }, status=status_code)

