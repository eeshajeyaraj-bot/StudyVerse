# StudyVerse — Python rebuild

This Django implementation is being developed alongside the existing React/Supabase application. The original application remains unchanged on `main`.

## Stack
- Python and Django
- PostgreSQL for deployment; SQLite is available for local first-run development
- Django built-in authentication, password hashing, sessions and CSRF protection
- Django server-rendered HTML templates

## Run locally
1. Open a terminal in the `python_app` folder.
2. Create and activate a virtual environment.
3. Install dependencies: `pip install -r requirements.txt`
4. Run database migrations: `python manage.py makemigrations core`
5. Apply migrations: `python manage.py migrate`
6. Create an admin account: `python manage.py createsuperuser`
7. Start the server: `python manage.py runserver`

Open `http://127.0.0.1:8000/`.

## Implemented foundation
- Signup, login and logout using Django authentication
- Server-side sessions, password hashing and CSRF-protected forms
- User study profiles
- Study rooms, memberships and room messages
- Protected dashboard
- Personal tasks with due dates, priorities and completion state
- Study timer sessions with start/finish and stored duration
- Calendar events
- Personal flashcards
- Notifications list and mark-as-read action
- Basic analytics calculated from saved sessions and tasks
- Django admin registration for project models

## Still to migrate or complete
- Friends, friend requests and private/direct messages
- Realtime room and direct chat (Django Channels/WebSockets)
- File, image, video and audio sharing with secure media storage
- Browser camera capture and voice-message recording
- Rich profile, appearance, privacy and account settings
- More complete notifications (events, delivery and unread counts)
- Study timer enhancements and session history filters
- Analytics charts and date-range filters
- Calendar editing/deletion and richer views
- Flashcard study/review mode, decks and progress tracking
- Study assistant integration
- Automated tests, deployment configuration and accessibility/UI styling

## Data migration warning
Existing Supabase users, profiles, rooms, messages, storage objects and policies have not been imported. The database schema and Row Level Security policies from the live Supabase project must be exported and mapped before production data is migrated. Do not delete or disable the original Supabase project during this rebuild.

## Configuration
Set `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=0`, `DJANGO_ALLOWED_HOSTS`, and `DATABASE_URL` in the deployment environment. Never commit real credentials. Do not use the development fallback secret in production.
