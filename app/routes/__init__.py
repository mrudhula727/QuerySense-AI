"""Blueprint registration for QuerySense AI."""

from flask import Flask
from app.routes.health import health_bp
from app.routes.auth import auth_bp
from app.routes.companies import companies_bp
from app.routes.departments import departments_bp
from app.routes.tickets import tickets_bp
from app.routes.kb import kb_bp
from app.routes.analytics import analytics_bp
from app.routes.notifications import notifications_bp
from app.routes.portal import portal_bp


def register_blueprints(app: Flask) -> None:
    """Attach all API and web view blueprints to the Flask application."""
    app.register_blueprint(portal_bp)
    app.register_blueprint(health_bp, url_prefix="/api/v1")
    app.register_blueprint(auth_bp, url_prefix="/api/v1/auth")
    app.register_blueprint(companies_bp, url_prefix="/api/v1/companies")
    app.register_blueprint(departments_bp, url_prefix="/api/v1/departments")
    app.register_blueprint(tickets_bp, url_prefix="/api/v1/tickets")
    app.register_blueprint(kb_bp, url_prefix="/api/v1/kb")
    app.register_blueprint(analytics_bp, url_prefix="/api/v1/analytics")
    app.register_blueprint(notifications_bp, url_prefix="/api/v1/notifications")
