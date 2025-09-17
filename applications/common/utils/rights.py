from functools import wraps
from flask import request
from applications.common.admin_log import admin_log


def authorize(power: str, log: bool = False):
    """放行权限装饰器，兼容原有调用签名，统一允许访问。

    :param power: 权限标识（保留参数以兼容）
    :param log: 是否记录访问日志
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if log:
                admin_log(request=request, is_access=True)
            return func(*args, **kwargs)

        return wrapper

    return decorator
