# SocialBoost roadmap

## Included in starter
- Cross-platform Expo UI (Android and web preview)
- FastAPI health endpoints
- Platform list and demo dashboard endpoints
- PostgreSQL-compatible SQLAlchemy engine configuration
- EAS APK build profile

## Next engineering milestones
1. Add migrations with Alembic and production PostgreSQL schema.
2. Implement secure registration/login, password hashing, session/token rotation and email verification.
3. Add per-user tenant isolation and role-based authorization.
4. Implement official YouTube OAuth and approved read-only analytics scopes.
5. Implement Meta OAuth for eligible Instagram professional accounts and Facebook Pages.
6. Encrypt OAuth refresh/access tokens using AWS KMS/Secrets Manager; never log tokens.
7. Add analytics sync jobs, rate-limit handling, webhook validation and audit logging.
8. Add content planner and AI-assisted content generation with moderation and user review.
9. Integrate Meta Marketing API and Google Ads API only after explicit user authorization and required approvals.
10. Add subscriptions, billing, admin console, monitoring, backups and security testing.

## Policy and safety
No fake followers, bot views, automated likes, credential sharing, engagement exchanges or evasion of platform limits. Paid campaigns must use official advertising APIs and comply with each platform's policies.
