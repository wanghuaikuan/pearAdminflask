import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from applications.extensions import db


class Area(db.Model):
    __tablename__ = 'admin_area'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True, comment='地区ID')
    areaname = db.Column(db.String(20), comment='地区名称')
    accuracy=db.Column(db.DECIMAL(12,8),comment='正确率')
    create_at = db.Column(db.DateTime, default=datetime.datetime.now, comment='创建时间')
    update_at = db.Column(db.DateTime, default=datetime.datetime.now, onupdate=datetime.datetime.now, comment='创建时间')
    MAE = db.Column(db.DECIMAL(12,8), comment='平均绝对误差')
    RMSE = db.Column(db.DECIMAL(12,8), comment='均方根误差')
    R = db.Column(db.DECIMAL(12,8), comment='决定系数')


