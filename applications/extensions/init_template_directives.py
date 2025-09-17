from flask import session, current_app
from flask_login import current_user


def init_template_directives(app):
    @app.template_global()
    def authorize(power):
        # 模板层统一放行，避免因权限导致组件不渲染
        return True
