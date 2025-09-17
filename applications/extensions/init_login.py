from flask_login import LoginManager, AnonymousUserMixin


class PublicUser(AnonymousUserMixin):
    @property
    def is_authenticated(self):
        return True

    username = 'public'
    id = 0
    role = []

def init_login_manager(app):
    login_manager = LoginManager()
    login_manager.init_app(app)
    # Treat anonymous users as authenticated to bypass login globally
    login_manager.anonymous_user = PublicUser
    login_manager.login_view = None

    @login_manager.user_loader
    def load_user(user_id):
        from applications.models import User
        user = User.query.get(int(user_id))
        return user
