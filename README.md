<img src="docs/brand/banner.svg" alt="StudyVerse — rooms, realtime chat and focus sessions in one place" width="100%">

**StudyVerse is a collaborative study workspace that keeps focus sessions, shared resources and conversation in one place, instead of scattering them across messaging apps and separate productivity tools.**

<p>
  <a href="https://study-verse-sable.vercel.app"><strong>Live demo ↗</strong></a> &nbsp;·&nbsp;
  <a href="#getting-started"><strong>Run it locally</strong></a> &nbsp;·&nbsp;
  <a href="#how-it-works"><strong>How it works</strong></a>
</p>

## Why it exists

Useful discussions, resources and study momentum get lost when a study group lives across several apps. StudyVerse puts the pieces of a study session next to each other: a room for the subject, a chat for the people, a place for shared material, and a timer and analytics to see how the time was spent.

## What it does

| Area | Features |
|:--|:--|
| **Rooms** | Subject-based study rooms with subject filtering, pinned items, shared resources and flashcard decks |
| **Chat** | Realtime direct and room chat with typing and presence indicators, plus image, video, audio and file sharing, browser camera capture and voice messages |
| **Focus** | A study timer with session history, subjects and tasks |
| **Insight** | A study analytics page with a 365-day heatmap, a weekly report and study streaks |
| **Planning** | A calendar, a task list and a flashcard review page |
| **Social** | Friends, account-scoped profiles, nicknames, appearance and privacy settings, and account-specific notifications |
| **AI** | A study assistant backed by an authenticated Edge Function |
| **Accounts** | Supabase Auth with protected routes, password reset and an email-verification banner |

## How it works

```mermaid
flowchart LR
    A[React app] --> B[Protected routes]
    B --> C[Supabase Auth]
    A --> D[Rooms and chat]
    D --> E[(Postgres + RLS)]
    D --> F[Realtime channels]
    A --> G[Media sharing]
    G --> H[Supabase Storage]
    A --> I[Timer and analytics]
    I --> E
    A --> J[Study assistant]
    J --> K[Edge Function]
    K --> L[LLM API]
```

| Look at | To see |
|:--|:--|
| [`src/App.jsx`](src/App.jsx) | Route map and protected-route shell |
| [`src/context`](src/context) | Auth and timer state shared across the app |
| [`src/components/RoomView.jsx`](src/components/RoomView.jsx) | The room experience |
| [`src/components/MediaComposer.jsx`](src/components/MediaComposer.jsx) | Attachments, camera capture and voice messages |
| [`src/pages/Analytics.jsx`](src/pages/Analytics.jsx) | Study-session analytics |
| [`supabase/functions/study-assistant`](supabase/functions/study-assistant/index.ts) | Session check, input limits and the model call |
| [`supabase/migrations`](supabase/migrations) | The schema and its row-level security policies |
| [`.github/workflows/ci.yml`](.github/workflows/ci.yml) | Lint and production build on every push to `main` |

## Built with

| Layer | Technologies |
|:--|:--|
| Frontend | React 19 · React Router · Vite · Recharts · custom CSS |
| Backend | Supabase Auth, Postgres, Realtime, Storage and Edge Functions (Deno) |
| Tooling | ESLint · GitHub Actions · Vercel |

## Getting started

```bash
git clone https://github.com/eeshajeyaraj-bot/StudyVerse.git
cd StudyVerse
npm install
cp .env.example .env
```

Add your own Supabase project values to `.env`:

```env
VITE_SUPABASE_URL=
VITE_SUPABASE_ANON_KEY=
```

Then start the app:

```bash
npm run dev
```

For a production check, run the same steps as CI:

```bash
npm run lint
npm run build
```

**Database.** The schema lives in [`supabase/migrations`](supabase/migrations). Apply it to your own Supabase project, along with the standalone policy scripts in [`supabase`](supabase).

**Study assistant.** Deploy the Edge Function and set its secret in your Supabase project. The function reads `OPENAI_API_KEY` and, optionally, `OPENAI_MODEL`. Keys are never exposed to the browser.

## Security

Never commit `.env` files or production credentials. The repository contains only `.env.example`; configure secrets locally and in Vercel and Supabase environments. See [SECURITY.md](SECURITY.md) for the checklist.

## Roadmap

- [x] Subject-based room discovery and pinned resources
- [x] AI study assistant
- [x] Weekly report and study streaks
- [x] Typing indicators and online presence
- [x] Unread counts
- [x] Room resources
- [x] Flashcards
- [x] Email verification
- [ ] Read receipts
- [ ] In-room message search
- [ ] Room notes
- [ ] Lightweight quizzes
- [ ] Stronger membership controls and row-level security coverage
- [ ] Abuse and rate-limit protection

## About

A student project, built solo by [Eesha Bharathy](https://github.com/eeshajeyaraj-bot) and maintained as part of a portfolio and hackathon application.

---

<sub>Part of the <a href="https://github.com/eeshajeyaraj-bot">EB.</a> project portfolio.</sub>
