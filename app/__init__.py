from flask import Flask

from app import db
from app.config import load_config
from app.routes import bp


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(load_config())

    if test_config is not None:
        app.config.from_mapping(test_config)

    db.init_app(app)
    app.register_blueprint(bp)

    return app
