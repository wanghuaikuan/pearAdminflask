from flask_cors import CORS
from applications import create_app
from applications.extensions import db
import os
from flask import Response

from flask import send_from_directory, redirect, url_for
app = create_app()

@app.route('/uploads/<path:filename>')
def upload_file(filename):
    return send_from_directory('uploads', filename)


if __name__ == '__main__':

    app.run( port=5000,debug=True)
