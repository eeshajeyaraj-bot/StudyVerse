# StudyVerse — Python application

The Django implementation is developed separately from the original React/Supabase application. The original application remains on `main`; this rebuild is developed on `python-rebuild`.

## Stack
- Python 3.12 and Django 5.1+
- PostgreSQL for deployment; SQLite for local first-run development
- Django Channels and Redis for WebSocket chat
- Django server-rendered HTML templates
- WhiteNoise for collected static assets

## Run locally without Docker
1. Open a terminal in the `python_app` folder.
2. Create and activate a virtual environment.
3. Install dependencies: `pip install -r requirements.txt`.
4. Apply migrations: `python manage.py migrate`.
5. Create an admin account: `python manage.py createsuperuser`.
6. Start the ASGI development server: `python manage.py runserver`.

Open http://127.0.0.1:8000/.

## Run the complete stack with Docker
From the repository root:
1. Copy `.env.example` to `.env`.
2. Set `DJANGO_SECRET_KEY` and `POSTGRES_PASSWORD`.
3. Run `docker compose up --build`.
4. Open http://localhost:8000/.
5. Create an admin account with `docker compose exec web python manage.py createsuperuser`.

## Run tests
From this folder:
```bash
python manage.py makemigrations --check --dry-run
python manage.py migrate --check
python manage.py check
python manage.py test core
```

GitHub Actions runs clean-database migration checks and the automated test suite against SQLite and PostgreSQL.

## Implemented
- Signup, login and logout using Django authentication, server-side sessions and CSRF-protected forms
- User study profiles, display name, avatar emoji and status
- Study rooms, explicit membership, room messages and protected attachments
- Personal tasks, due dates, priorities and completion state
- Study timer sessions, stored duration and streak tracking
- Calendar events and personal flashcards with spaced-repetition intervals
- Exam planner, syllabus topics and generated study tasks
- Private subject notes with create, edit, delete and search
- Daily study goals, weekly study chart and progress analytics
- Notifications, friend requests and private one-to-one messages
- Authenticated AI study assistant with server-side OpenAI API calls and session-based conversation history
- WebSocket live updates with room-membership and friendship checks
- Upload extension/MIME validation and a 25 MB file limit
- Django admin registration for project models

## Deployment notes
- Docker Compose starts Django, PostgreSQL and Redis with persistent volumes.
- The container applies migrations and collects static assets before starting Daphne.
- Set a strong `DJANGO_SECRET_KEY`, `POSTGRES_PASSWORD`, `DJANGO_ALLOWED_HOSTS` and `DJANGO_CSRF_TRUSTED_ORIGINS` in the deployment environment.
- The Compose file disables HTTPS redirect for local HTTP development. Enable `DJANGO_SECURE_SSL_REDIRECT=1` behind a correctly configured HTTPS reverse proxy in production.
- Redis is required for WebSocket fan-out across multiple workers. The in-memory channel layer is only a local fallback.
- Uploaded files are private and stored in the persistent `studyverse_media` volume. For production, use private object storage or a protected persistent volume with backups and access controls.
- Extension and MIME checks are not malware scanning. Add antivirus/content inspection before accepting untrusted uploads publicly.
- Do not expose `private_media/` as a public static directory.

## Remaining work
- Cloud object storage and malware scanning
- Read receipts, typing indicators and presence
- WebSocket retry/reconnect and automated WebSocket tests
- File previews, upload progress and media management
- More complete privacy, account and appearance settings
- Advanced analytics and study assistant integration
- Editing/deleting calendar events and exam plans
- Flashcard decks and import/export
- Production deployment, backups, monitoring and accessibility review

## Data migration warning
Existing Supabase users, profiles, rooms, messages, storage objects and policies have not been imported. Export and map the existing Supabase schema and data before any production cutover. Do not delete or disable the original Supabase project during the rebuild.

Never commit real credentials or use the development fallback secret in production.
