from flask import Flask, Blueprint

from applications.view.system.dict import bp as dict_bp
from applications.view.system.file import bp as file_bp
from applications.view.system.index import bp as index_bp
from applications.view.system.log import bp as log_bp
from applications.view.system.mail import bp as mail_bp
from applications.view.system.monitor import bp as monitor_bp
from applications.view.system.passport import bp as passport_bp
from applications.view.system.power import bp as power_bp  
from applications.view.system.rights import bp as right_bp
from applications.view.system.role import bp as role_bp
from applications.view.system.user import bp as user_bp
from applications.view.system.dept import bp as dept_bp
from applications.view.system.modelGanhan import bp as ganHan_bp
from applications.view.system.screen import bp as screen_bp
from applications.view.system.price import bp as price_bp
from applications.view.system.bug import bp as bug_bp
from applications.view.system.guanGai import bp as guanGai_bp
from applications.view.system.guanGaiScreen import bp as guanGaiScreen_bp
from applications.view.system.bugScreen import bp as bugScreen_bp
from applications.view.system.priceScreen import bp as priceScreen_bp
from applications.view.system.data.feature import bp as feature_bp
diag_bp = None
# 创建sys
system_bp = Blueprint('system', __name__, url_prefix='/system')


def register_system_bps(app: Flask):
    # 在admin_bp下注册子蓝图
    # 定义需要注册的蓝图列表
    system_blueprints = [
        guanGaiScreen_bp,
        bugScreen_bp,
        priceScreen_bp,
        user_bp,
        file_bp,
        monitor_bp,
        log_bp,
        power_bp,  # 已取消：权限模块
        role_bp,
        dict_bp,
        mail_bp,
        passport_bp,
        right_bp,
        dept_bp,
        ganHan_bp,
        screen_bp,
        price_bp,
        bug_bp,
        guanGai_bp,
        
        feature_bp,
        # video_bp
    ]

    # 注册 system_blueprints 列表中的所有蓝图
    for bp in system_blueprints:
        system_bp.register_blueprint(bp)

    # 注册单独的蓝图
    app.register_blueprint(index_bp)
    app.register_blueprint(system_bp)

