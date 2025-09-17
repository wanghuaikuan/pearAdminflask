from tomlkit import comment

from applications.extensions import db

class Image(db.Model):
    __tablename__ = 'image'
    id = db.Column(db.Integer, primary_key=True, comment='图片序号')
    content = db.Column(db.Text,comment='图像内容')
