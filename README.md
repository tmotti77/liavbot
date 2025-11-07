# Recruitment Assistant

AI-powered recruitment assistant for finding and engaging with potential candidates across multiple platforms.

## 🚀 Features

- **Multi-platform Support**: Currently supports Telegram, with more platforms coming soon
- **AI-Powered Messaging**: Generate personalized messages using AI
- **Candidate Management**: Track candidates and conversations in one place
- **Automated Outreach**: Schedule and automate candidate outreach
- **Modern Web Interface**: Built with React, TypeScript, and shadcn/ui
- **Real-time Updates**: Stay in sync with the latest candidate interactions

## Tech Stack

### Backend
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

### Frontend
- React 18
- TypeScript
- Vite
- shadcn/ui
- Tailwind CSS
- React Query
- React Hook Form
- React Router

## Getting Started

### Backend Setup
1. Clone the repository
2. Set up environment variables (copy `.env.example` to `.env`)
3. Run `docker-compose up -d`
4. Access the API at `http://localhost:8000`

### Frontend Setup
1. Navigate to the frontend directory: `cd frontend`
2. Install dependencies: `npm install`
3. Copy `.env.example` to `.env` and configure if needed
4. Start the development server: `npm run dev`
5. Access the app at `http://localhost:5173`

## Project Structure

```
recruitment-assistant/
├── app/               # Backend application
│   ├── api/           # API endpoints
│   ├── core/          # Core configurations
│   ├── models/        # Database models
│   ├── scrapers/      # Platform-specific scrapers
│   ├── services/      # Business logic
│   └── utils/         # Utility functions
├── frontend/          # Frontend application
│   ├── public/        # Static files
│   ├── src/           # Source code
│   │   ├── components/ # Reusable components
│   │   ├── pages/     # Page components
│   │   ├── lib/       # Utilities and API client
│   │   └── App.tsx    # Main application component
│   └── package.json   # Frontend dependencies
├── config/            # Configuration files
├── scripts/           # Utility scripts
└── tests/             # Test files
```

## Development

### Backend
- Run migrations: `alembic upgrade head`
- Run tests: `pytest`
- Format code: `black .`
- Lint code: `flake8`

### Frontend
- Start dev server: `npm run dev`
- Build for production: `npm run build`
- Run tests: `npm test`
- Format code: `npm run format`
- Lint code: `npm run lint`

## License

MIT
