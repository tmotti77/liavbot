from fastapi import Request
from fastapi_admin.app import app as admin_app
from fastapi_admin.depends import get_current_admin
from fastapi_admin.template import templates
from fastapi_admin.widgets import displays, inputs
from fastapi_admin.resources import Link, Model, Field

from app.models import User, Candidate, Message
from app.core.security import get_password_hash

# Admin dashboard home
@admin_app.get("/")
async def home(request: Request):
    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "title": "Recruitment Assistant Dashboard",
            "stats": {
                "candidates": await Candidate.all().count(),
                "messages": await Message.all().count(),
                "active_campaigns": 0,  # TODO: Implement campaign tracking
            },
        },
    )

# User admin
@admin_app.register
class UserResource(Model):
    label = "Users"
    model = User
    icon = "fas fa-users"
    page_pre_title = "User List"
    page_title = "User Management"
    
    async def get_queryset(self):
        return User.all()
    
    fields = [
        "id",
        "email",
        "full_name",
        "is_active",
        "is_superuser",
        "created_at",
        "updated_at",
    ]
    
    async def on_model_change(self, data, model, is_created):
        if is_created and "password" in data:
            data["hashed_password"] = get_password_hash(data.pop("password"))
        return await super().on_model_change(data, model, is_created)

# Candidate admin
@admin_app.register
class CandidateResource(Model):
    label = "Candidates"
    model = Candidate
    icon = "fas fa-user-tie"
    page_pre_title = "Candidate List"
    page_title = "Candidate Management"
    
    async def get_queryset(self):
        return Candidate.all().prefetch_related("messages")
    
    fields = [
        "id",
        "first_name",
        "last_name",
        "email",
        "phone",
        "platform",
        "status",
        "score",
        "created_at",
        "updated_at",
        Field(
            name="messages",
            label="Messages",
            display=displays.DisplayOnly(),
        ),
    ]

# Message admin
@admin_app.register
class MessageResource(Model):
    label = "Messages"
    model = Message
    icon = "fas fa-envelope"
    page_pre_title = "Message List"
    page_title = "Message Management"
    
    async def get_queryset(self):
        return Message.all().prefetch_related("candidate")
    
    fields = [
        "id",
        "candidate",
        "content",
        "direction",
        "status",
        "is_automated",
        "created_at",
        "updated_at",
    ]

# Add navigation links
admin_app.add_view(Link(
    label="Home",
    url="/admin",
    icon="fas fa-home",
    target="_self",
))

admin_app.add_view(Link(
    label="Documentation",
    url="/docs",
    icon="fas fa-book",
    target="_blank",
))
