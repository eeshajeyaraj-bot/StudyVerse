# StudyVerse — Python rebuild

This is the new Django implementation being developed alongside the existing React/Supabase application. The original application remains unchanged on `main`.

## Stack
- Python and Django
- PostgreSQL in deployment; SQLite is available for local first-run development
- Django's built-in authentication and server-rendered templates

## Run locally
1. Create and activate a virtual environment.
2. Install dependencies: `pip install -r requirements.txt`
3. Run migrations: `python manage.py migrate`
4. Create an admin account: `python manage.py createsuperuser`
5. Start the server: `python manage.py runserver`

Open `http://127.0.0.1:8000/`.

## Current implementation
- Django login, logout, and signup
- Server-side session authentication and CSRF-protected forms
- User study profiles
- Study rooms, memberships, and room messages
- Protected dashboard and room pages

## Migration status
This is the first foundation, not a claim that every feature from the original app has been ported. Next work should migrate tasks, timer/session history, analytics, friends/direct messages, notifications, file sharing/storage, calendar, flashcards, settings, and the study assistant. Realtime messaging and media uploads need dedicated Django Channels and storage work. Existing Supabase data and policies have not been migrated; export and mapping must be reviewed before any production cutover.

## Configuration
Set `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=0`, `DJANGO_ALLOWED_HOSTS`, and `DATABASE_URL` in the deployment environment. Never commit real credentials. Do not use the development fallback secret in production.
