# Runbook: Database Connection Pool Exhausted

## Symptoms
- Logs show: `connection pool exhausted`, `too many connections`, `FATAL: remaining connection slots reserved`
- Application hanging on DB queries
- Timeout errors from database layer
- PostgreSQL: `FATAL: sorry, too many clients already`

## Immediate Actions
1. Check active DB connections:
   ```sql
   SELECT count(*), state FROM pg_stat_activity GROUP BY state;
   SELECT count(*) FROM pg_stat_activity WHERE datname = '<your_db>';
   ```
2. Check max connections: `SHOW max_connections;`
3. Identify long-running queries:
   ```sql
   SELECT pid, now() - query_start AS duration, query, state
   FROM pg_stat_activity
   WHERE state != 'idle'
   ORDER BY duration DESC;
   ```

## Root Cause Investigation
- Connection leak in application code (connections not closed after use)
- Pool size misconfigured (too small for current load)
- Long-running transactions holding connections
- Spike in traffic without connection pooling (PgBouncer not in front)
- Deadlock causing queries to hang indefinitely

## Resolution Steps
1. **Immediate**: Kill idle/stuck connections
   ```sql
   SELECT pg_terminate_backend(pid)
   FROM pg_stat_activity
   WHERE state = 'idle'
   AND query_start < now() - interval '10 minutes';
   ```
2. **Restart application** to release leaked connections
3. **Increase pool size** temporarily in application config
4. **Add PgBouncer** as connection pooler if not already in place

## Prevention
- Always use connection pooling (PgBouncer or HikariCP)
- Set connection timeouts and idle connection cleanup
- Monitor connection count and alert at 80% of max_connections
- Use `STATEMENT_TIMEOUT` to kill runaway queries automatically

## Escalation
If connections are exhausted due to a DDoS or traffic spike, escalate to infrastructure.
If deadlock detected, escalate to the database team with the query plan.
