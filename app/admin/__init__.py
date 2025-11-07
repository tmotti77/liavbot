from fastapi import FastAPI
from fastapi_admin.app import app as admin_app
from fastapi_admin.providers.login import UsernamePasswordProvider

from app.core.config import settings
from app.db.session import async_engine

async def setup_admin(app: FastAPI):
    # Configure admin app
    admin_app.add_view(
        UsernamePasswordProvider(
            login_logo_url="https://preview.tabler.io/static/logo.svg",
            admin_title="Recruitment Assistant Admin",
            logo_url=None,
            template="adminlte",
        )
    )
    
    # Mount admin app
    app.mount("/admin", admin_app)
