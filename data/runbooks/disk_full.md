# Runbook: Disk Space Full / No Space Left on Device

## Symptoms
- Logs contain: `No space left on device`, `ENOSPC`, `disk full`
- Services failing to write logs or temp files
- Database write failures
- Application throwing IOError or DiskFullException

## Immediate Actions
1. Check disk usage: `df -h`
2. Find largest directories: `du -sh /* 2>/dev/null | sort -rh | head -20`
3. Find largest files: `find / -type f -size +500M 2>/dev/null`
4. Check for log file explosion: `ls -lah /var/log/`

## Common Culprits
- Log files not rotated (check `/var/log/`)
- Core dump files accumulating (`/var/crash/`, `/tmp/`)
- Docker images and stopped containers
- Old package cache (`/var/cache/apt/`)
- Application generating temp files without cleanup

## Resolution Steps
1. **Immediate relief** — clear safe-to-delete files:
   ```bash
   # Clear apt cache
   apt-get clean
   # Remove old logs
   journalctl --vacuum-size=500M
   # Remove docker unused data
   docker system prune -f
   # Find and remove core dumps
   find /var/crash -name "*.crash" -delete
   ```
2. **If log files**: Configure logrotate properly
3. **If database**: Archive old data to cold storage
4. **Expand disk**: Request disk expansion from infrastructure team

## Prevention
- Set up disk usage alerts at 70% and 85%
- Configure log rotation for all services
- Implement automated cleanup cron jobs
- Set application-level log retention policies

## Escalation
If disk is full due to unexpected data growth, escalate to data engineering team.
