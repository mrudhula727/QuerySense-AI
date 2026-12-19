"""Flask application factory for QuerySense AI (SRS 2.1, NFR-11)."""

from flask import Flask, jsonify

from app.config import Config
from app.routes import register_blueprints


def create_app(config_class: type[Config] = Config) -> Flask:
    """Create and configure the modular monolithic Flask application."""
    app = Flask(__name__)
    app.config.from_object(config_class)
    app.url_map.strict_slashes = False

    register_blueprints(app)
    _register_error_handlers(app)
    return app


def _register_error_handlers(app: Flask) -> None:
    """Register controlled JSON error handlers (SRS NFR-7)."""

    @app.errorhandler(400)
    def bad_request(err):
        return jsonify({
            "success": False,
            "data": None,
            "error": {"code": "BAD_REQUEST", "message": str(err)},
        }), 400

    @app.errorhandler(403)
    def forbidden(err):
        return jsonify({
            "success": False,
            "data": None,
            "error": {"code": "FORBIDDEN", "message": "Access denied."},
        }), 403

    @app.errorhandler(404)
    def not_found(err):
        return jsonify({
            "success": False,
            "data": None,
            "error": {"code": "NOT_FOUND", "message": "Resource not found."},
        }), 404

    @app.errorhandler(500)
    def internal_error(err):
        return jsonify({
            "success": False,
            "data": None,
            "error": {"code": "INTERNAL_ERROR", "message": "An unexpected error occurred."},
        }), 500
