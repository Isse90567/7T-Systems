# Caching template

- Use the project's own Redis ACL user.
- Prefix every key with `<project>:`.
- Keep TTLs and invalidation rules in project code.
- Do not share cache values across projects.
- Treat cache misses/Redis errors as non-fatal in request paths.

The Spot Automation `RedisCache` pattern (`get_or_load`, fixed TTL map) is a reference, not a shared runtime dependency.
