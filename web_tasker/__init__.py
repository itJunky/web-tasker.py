# -*- coding: utf-8 -*-
import os
from flask import Flask
from flask_bootstrap import Bootstrap

DEFAULT_CONFIG_FILENAME = 'config_db.py'
DEFAULT_DOCKER_INSTANCE_PATH = '/code'
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))


def resolve_instance_path(config_filename=DEFAULT_CONFIG_FILENAME, instance_path=None):
    if instance_path:
        return os.path.abspath(instance_path)

    env_instance_path = os.environ.get('WEB_TASKER_INSTANCE_PATH')
    if env_instance_path:
        return os.path.abspath(env_instance_path)

    if os.path.isabs(config_filename):
        return os.path.dirname(config_filename)

    for candidate in (PROJECT_ROOT, DEFAULT_DOCKER_INSTANCE_PATH):
        if os.path.isfile(os.path.join(candidate, config_filename)):
            return os.path.abspath(candidate)

    return PROJECT_ROOT


def create_app(config_filename=DEFAULT_CONFIG_FILENAME, instance_path=None):
    resolved_instance_path = resolve_instance_path(config_filename, instance_path)
    config_path = (
        config_filename
        if os.path.isabs(config_filename)
        else os.path.join(resolved_instance_path, config_filename)
    )

    # for static files
    app = Flask(__name__, instance_relative_config=True, instance_path=resolved_instance_path)
    app.config.from_pyfile(config_path)
    app.config['STATIC_URL_PATH'] = 'static'
    # app.config['DEBUG'] = True

    bootstrap = Bootstrap()
    bootstrap.init_app(app)

    # app.register_blueprint(app)

    ## prepare database
    from web_tasker.models import db
    db.init_app(app)

    with app.app_context():
        db.create_all()

    # show startup flask variables
    # from pprint import pprint
    # items = app.config.viewitems()
    # for i in items: pass
    # print(i)

    return app


app = create_app(os.environ.get('WEB_TASKER_CONFIG', DEFAULT_CONFIG_FILENAME))

# run url handler after all prepare code
import web_tasker.views
