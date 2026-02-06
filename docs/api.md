# API Overview

Base path: `/api/v1`

## Auth
- `POST /auth/login`
- `POST /auth/refresh`
- `POST /auth/totp/verify`
- `GET /auth/me`
- `GET /auth/sessions`
- `POST /auth/sessions/revoke-all`
- `POST /auth/sessions/{session_id}/revoke`
- `POST /auth/logout`

## Users
- `GET /users`
- `POST /users`
- `PATCH /users/{id}`
- `DELETE /users/{id}`

## Nodes
- `GET /nodes`
- `POST /nodes`
- `PATCH /nodes/{id}`
- `POST /nodes/{id}/sync`
- `GET /nodes/{id}/trust`
- `POST /nodes/{id}/trust/rotation-token`
- `POST /nodes/{id}/trust/rotate`

## Inbounds
- `GET /inbounds`
- `POST /inbounds`
- `PATCH /inbounds/{id}`
- `POST /inbounds/{id}/apply`
- `DELETE /inbounds/{id}`

## Profiles
- `GET /profiles`
- `POST /profiles`

## Subscriptions
- `GET /subscriptions`
- `POST /subscriptions`
- `POST /subscriptions/{user_id}/revoke`
- `GET /subscriptions/{token}`

## Import / Migration
- `POST /import/marzban/preview`
- `POST /import/marzban/apply`
- `POST /import/3x-ui/preview`
- `POST /import/3x-ui/apply`

## Usage + Ops
- `GET /usage/users/{id}`
- `GET /usage/nodes/{id}`
- `GET /audit`
- `GET /health`
- `GET /metrics`
- `GET /backup/export`
- `POST /backup/import/preview`
- `POST /backup/import/apply`
