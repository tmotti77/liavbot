# Recruitment Assistant

AI-powered recruitment assistant for finding and engaging with potential candidates across multiple platforms.

## 🚀 Features

- **Multi-platform Support**: Currently supports Telegram, with more platforms coming soon
- **AI-Powered Messaging**: Generate personalized messages using AI
- **Candidate Management**: Track candidates and conversations in one place
- **Automated Outreach**: Schedule and automate candidate outreach
- **Response Tracking**: Monitor and manage candidate responses
- Rate limiting and compliance management
- Analytics dashboard

## Tech Stack

- Python 3.10+
- FastAPI
- PostgreSQL
- SQLAlchemy 2.0
- Pydantic v2
- Playwright
- OpenAI API
- Docker
- Redis
- Dramatiq

## Getting Started

1. Clone the repository
2. Set up environment variables (copy `.env.example` to `.env`)
3. Run `docker-compose up -d`
4. Access the API at `http://localhost:8000`

## Project Structure

```
recruitment-assistant/
├── app/
│   ├── api/           # API endpoints
│   ├── core/          # Core configurations
│   ├── models/        # Database models
│   ├── scrapers/      # Platform-specific scrapers
│   ├── services/      # Business logic
│   └── utils/         # Utility functions
├── config/            # Configuration files
├── scripts/           # Utility scripts
└── tests/             # Test files
```
