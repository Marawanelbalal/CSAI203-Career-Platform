"""Blueprint registration helper for Rabie's feature slices.

Marawan's application factory should call ``register_rabie_blueprints(app)``
after creating the Flask application.
"""

from flask import Flask

from src.controllers.application_controller import bp as applications_bp
from src.controllers.interview_controller import bp as interviews_bp
from src.controllers.resume_controller import bp as resumes_bp
from src.controllers.review_controller import bp as review_bp
from src.controllers.search_controller import bp as search_bp


def register_rabie_blueprints(app: Flask) -> None:
    for blueprint in (resumes_bp, search_bp, applications_bp, interviews_bp, review_bp):
        app.register_blueprint(blueprint)
