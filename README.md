# InvestVault

Founders list startups and open funding rounds. Investors place bids, founders accept or reject them, and both sides chat in real time.

## Stack
React + TypeScript (Vite), Django REST Framework, Django Channels, PostgreSQL, Redis (channel layer), JWT.

## Features
- Role-based API permissions and ownership checks for founders and investors
- Rotating refresh tokens with blacklisting, including on logout
- A bid can be decided only once (conditional database update)
- Persisted chat over WebSockets (`/ws/chat/<conversation_id>/`)

## Run
    docker compose up
Frontend: http://localhost:5173. API: http://localhost:8000/api

## Test
    docker compose exec backend python manage.py test apps

## API
- `/api/auth/` register, login, refresh, logout, me
- `/api/startups/`, `/api/founders/`, `/api/investors/`
- `/api/investments/funding-rounds/`, `/api/investments/bids/`
- `/api/chat/conversations/`, `/api/chat/messages/`
