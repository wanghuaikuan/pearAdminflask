from flask import Blueprint, render_template

from applications.common.utils.rights import authorize

bp = Blueprint('priceScreen', __name__, url_prefix='/priceScreen')


@bp.get('/')
@authorize("system:model:priceScreen")
def main():
    return render_template('system/model/priceScreen.html')
