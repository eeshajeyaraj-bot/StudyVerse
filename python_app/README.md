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
4. Generate database migrations: `python manage.py makemigrations core`
5. Apply migrations: `python manage.py migrate`
6. Create an admin account: `python manage.py createsuperuser`
7. Start the server: `python manage.py runserver`

Open `http://127.0.0.1:8000/`.

## Implemented so far
- Signup, login and logout using Django authentication
- Server-side sessions, password hashing and CSRF-protected forms
- User study profiles with editable display name, avatar emoji and status
- Study rooms, memberships and room messages (standard form submissions)
- Protected dashboard
- Personal tasks with due dates, priorities and completion state
- Study timer sessions with start/finish and stored duration
- Calendar events
- Personal flashcards
- Notifications list and mark-as-read action
- Basic analytics calculated from saved sessions and tasks
- Friend search by account username and friend requests
- Accept/decline incoming friend requests
- Private one-to-one messages restricted to accepted friends
- Notifications for friend requests, accepted requests and new private messages
- Django admin registration for project models

## Still to migrate or complete
- Realtime room and direct chat (Django Channels/WebSockets); current chat updates on page refresh
- File, image, video and audio sharing with secure media storage
- Browser camera capture and voice-message recording
- More complete privacy, account and appearance settings
- More complete notifications (delivery, preferences and unread message indicators)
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
