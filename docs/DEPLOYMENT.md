# Deployment

## Docker (recommended)

Build and run:

```bash
make docker-build
make docker-up
```

The container stores the SQLite database in a persistent volume at `/data`.

## Fly.io

This repository includes a starter `fly.toml`.

Typical steps:

1. Install Fly CLI
2. Create the app
3. Create a volume (`upa_data`) for `/data`
4. Set secrets (JWT + VAPID keys)
5. Deploy

Secrets to set:

- `UPA_JWT_SECRET`
- `UPA_VAPID_PRIVATE_KEY` and `UPA_VAPID_PUBLIC_KEY` (optional)

## Caddy reverse proxy (optional)

If you run behind a reverse proxy, the repo includes a `Caddyfile` starter.

## Backups

For SQLite, ensure periodic backups of the `/data` volume.

