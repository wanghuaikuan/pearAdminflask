from flask import Blueprint, render_template

from applications.common.utils.rights import authorize

bp = Blueprint('bugScreen', __name__, url_prefix='/bugScreen')


@bp.get('/')
@authorize("system:model:bugScreen")
def main():
    return render_template('system/model/bugScreen.html')
