# Deploying Risk360 to risk360.prodashin.com

This MVP now includes a FastAPI backend and PostgreSQL database. For a live demo
at `risk360.prodashin.com`, deploy it as a lightweight web app rather than a
static-only site.

## Recommended demo hosting

Good first choices:

- Render
- Railway
- Fly.io
- AWS Lightsail
- Azure App Service
- A small Linux VPS

Runtime command:

```bash
python3 scripts/init_postgres.py
uvicorn risk360_app.main:app --host 0.0.0.0 --port 8080
```

For production, set `DATABASE_URL`, `HOST`, and `PORT` with environment
variables. On Lightsail, run Uvicorn behind Nginx or Apache as a reverse proxy.

## DNS

1. Deploy the Risk360 app to the hosting provider.
2. Add the custom domain:
   - `risk360.prodashin.com`
3. In the DNS manager for `prodashin.com`, create the CNAME record requested by
   the hosting provider.

Typical DNS record:

```text
Type: CNAME
Name: risk360
Value: cname.vercel-dns.com or the provider-specific target
```

## WordPress coexistence

The current ProDash production site can remain on WordPress. The recommended
setup is:

- `prodashin.com` serves WordPress.
- `risk360.prodashin.com` serves the Risk360 app.
- Both can run on the same physical server behind Apache/Nginx if the server
  supports Python apps or reverse proxying.
- If the current WordPress host is shared cPanel hosting without Python app
  support, keep WordPress where it is and point `risk360.prodashin.com` to a
  separate app host.

For production, use a separate database/user for Risk360. Do not store SaaS
customer data inside the WordPress database.

## Static-only fallback

If you want to publish only the marketing page without database-backed API
features, this project can still be adapted for Vercel, Netlify, Cloudflare
Pages, or S3 + CloudFront. The dashboard will need either a hosted API URL or a
static data fallback before using that path.

## Production notes

- Use PostgreSQL with a dedicated database user before storing real customer
  data.
- Move demo leads into a CRM, email workflow, or secure backend queue.
- Add analytics once privacy requirements are decided.
- Add a Content Security Policy after final third-party services are selected.
- When real customer data is introduced, move from this static MVP to a
  backend-backed SaaS architecture with authentication, tenant isolation, audit
  logs, encrypted storage, and secure connector handling.
