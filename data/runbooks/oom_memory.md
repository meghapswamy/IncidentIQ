# Runbook: OOMKilled / Out of Memory Errors

## Symptoms
- Pod status shows `OOMKilled`
- Logs contain: `Out of memory`, `Cannot allocate memory`, `Killed process`
- Application crashes with exit code 137
- System logs show: `oom_kill_process`, `memory cgroup out of memory`

## Immediate Actions
1. Identify the affected process: `dmesg | grep -i "killed process"`
2. Check current memory usage: `free -h` and `top -o %MEM`
3. Find which process consumed the most memory: `ps aux --sort=-%mem | head -20`
4. Check if the pod/service has memory limits set too low

## Root Cause Investigation
- Check for memory leaks: monitor heap usage over time
- Review recent code deployments — new code may have introduced a leak
- Check if traffic spike caused memory exhaustion
- Look for infinite loops or unbounded caching

## Resolution Steps
1. **Immediate**: Restart the affected service to restore availability
   ```bash
   systemctl restart <service-name>
   # or for kubernetes
   kubectl rollout restart deployment/<deployment-name>
   ```
2. **Short-term**: Increase memory limits if traffic is legitimately higher
3. **Long-term**: Profile the application memory usage with heap dumps
4. Add memory usage alerting at 80% threshold

## Prevention
- Set appropriate memory requests and limits in pod specs
- Implement circuit breakers to reject requests when memory is high
- Schedule regular heap profiling in staging

## Escalation
Escalate to the application team if memory leak is confirmed in code.
Severity: HIGH if production service is down, MEDIUM if degraded.
