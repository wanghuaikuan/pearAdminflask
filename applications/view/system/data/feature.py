from flask import Blueprint, render_template


from applications.common.utils.rights import authorize

bp = Blueprint('feature', __name__, url_prefix='/feature')


# 首页
@bp.get('/main')
@authorize("system:feature:main")
def main():
    return render_template('system/video/feature.html')
