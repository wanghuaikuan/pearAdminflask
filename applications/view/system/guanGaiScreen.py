from flask import Blueprint, render_template

from applications.common.utils.rights import authorize

bp = Blueprint('guanGaiScreen', __name__, url_prefix='/guanGaiScreen')


@bp.get('/')
@authorize("system:model:screen1")
def main():
    return render_template('system/model/guanGaiScreen.html')
