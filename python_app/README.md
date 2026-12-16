# StudyVerse — Python rebuild

This Django implementation is being developed alongside the existing React/Supabase application. The original application remains unchanged on `main`.

## Stack
- Python and Django
- PostgreSQL for deployment; SQLite is available for local first-run development
- Django Channels for WebSocket chat
- Redis channel layer for multi-worker deployments; local development falls back to an in-memory channel layer
- Django server-rendered HTML templates

## Run locally
1. Open a terminal in the `python_app` folder.
2. Create and activate a virtual environment.
3. Install dependencies: `pip install -r requirements.txt`
4. Apply committed migrations: `python manage.py migrate`
5. Create an admin account: `python manage.py createsuperuser`
6. Start the ASGI-enabled development server: `python manage.py runserver`

Open `http://127.0.0.1:8000/`.

## Run tests
From the `python_app` folder, run:
```bash
python manage.py check
python manage.py test core
```
The GitHub Actions workflow verifies that model changes have committed migrations, applies those migrations, runs Django checks, collects static assets, and runs the core test suite against SQLite and PostgreSQL.

Voice recording requires microphone permission and a secure browser context (localhost or HTTPS).

## Implemented so far
- Signup, login and logout using Django authentication
- Server-side sessions, password hashing and CSRF-protected forms
- User study profiles with editable display name, avatar emoji and status
- Study rooms with explicit join actions, membership-protected messages and attachments
- Personal tasks with due dates, priorities and completion state
- Study timer sessions with start/finish and stored duration
- Calendar events and personal flashcards with due dates, review ratings and spaced-repetition intervals
- Exam planner with exam dates, syllabus topics, topic completion and calendar integration
- Private subject notes with create, edit, delete and full-text keyword search
- Daily study goal, today progress summary, forgiving one-day study streak and browser-persisted dark mode
- Weekly study-time chart, syllabus completion count and due-flashcard summary
- Exam syllabus topics automatically scheduled as dated study tasks
- Responsive shared layout and student-first dashboard with quick-start actions
- Notifications list and mark-as-read action
- Basic analytics calculated from saved sessions and tasks
- Friend search, friend requests, accept/decline/retry and private one-to-one messages
- Private room and direct-message attachments: images, videos, audio and common documents
- Browser voice recording using MediaRecorder; recordings are sent as audio attachments
- WebSocket live updates for room and direct messages, with membership/friendship checks repeated before each delivered event
- Protected attachment delivery: downloads require room membership or being a participant in the accepted-friend conversation
- Upload extension/MIME checks and a 25 MB per-file limit
- Django admin registration for project models

## Production configuration notes
- Set `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=0`, `DJANGO_ALLOWED_HOSTS`, and `DATABASE_URL`. Production mode refuses to start without a secret key and enables secure session/CSRF cookies and HTTPS redirect by default; only disable the redirect when your hosting proxy handles HTTPS correctly.
- Set `REDIS_URL` to a Redis connection URL for WebSocket updates across multiple application workers. Without it, the in-memory channel layer is for local development only.
- Configure a production ASGI server and HTTPS/WSS. Microphone access requires localhost or HTTPS.
- `private_media/` stores uploaded files locally in development. For production, use private object storage or a protected persistent volume, with backups and access controls. Do not expose this folder as a public static directory.
- The upload checks validate extension, browser MIME type and file size; they are not malware scanning. Add server-side antivirus/content inspection before accepting untrusted uploads in a public production deployment.
- Set an upload size limit at the reverse proxy as well as in Django.

## Still to migrate or complete
- Cloud/private object storage integration and malware scanning
- Group chat and direct-message read receipts, typing indicators and presence
- Better retry/reconnect handling and automated WebSocket tests
- File previews, upload progress and media management/deletion
- Richer privacy, account and appearance settings
- More complete notifications and preferences
- More advanced analytics filters and comparison views
- Exam-plan editing and automatic daily task breakdown from syllabus
- Calendar editing/deletion and richer views
- Flashcard decks, import/export and more advanced review scheduling
- Study assistant integration
- Automated tests, deployment configuration and accessibility/UI styling

## Data migration warning
Existing Supabase users, profiles, rooms, messages, storage objects and policies have not been imported. The database schema and Row Level Security policies from the live Supabase project must be exported and mapped before production data is migrated. Do not delete or disable the original Supabase project during this rebuild.

Never commit real credentials. Do not use the development fallback secret in production.
