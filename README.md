# StudyVerse

StudyVerse is a collaborative study workspace for focused study, planning, peer learning and progress tracking.

## Python application

The active Python rebuild lives in [`python_app/`](python_app/). It uses Django, PostgreSQL, Django Channels and Redis, with server-rendered templates.

### Run with Docker

1. Copy `.env.example` to `.env`.
2. Set a unique `DJANGO_SECRET_KEY` and `POSTGRES_PASSWORD`.
3. Start the services:

```bash
docker compose up --build
```

4. Open http://localhost:8000/.
5. Create an administrator:

```bash
docker compose exec web python manage.py createsuperuser
```

### Run without Docker

See [Python application setup](python_app/README.md) for virtual-environment, database and test instructions.

## Current implementation

- Django signup, login, logout and account-scoped profiles
- Study rooms, membership controls, live room and direct chat
- Tasks, focus sessions, calendar, exams and syllabus planning
- Flashcards, notes, notifications and study analytics
- Authenticated AI study assistant with server-side API-key handling
- Protected media downloads and upload validation
- PostgreSQL and SQLite migrations with automated CI checks

## Project structure

- `python_app/` — Django implementation
- `src/`, `package.json`, `supabase/` — original React/Supabase application retained during the rebuild

The Python rebuild is developed on the `python-rebuild` branch. The original `main` branch is kept separate and unchanged by this migration work.

## Security

Never commit real secrets or production database credentials. Use HTTPS in production, set `DJANGO_DEBUG=0`, configure allowed hosts and trusted origins, and use private persistent storage for uploaded files. Review [SECURITY.md](SECURITY.md) before deployment.
