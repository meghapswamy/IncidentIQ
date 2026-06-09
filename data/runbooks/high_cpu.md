# Runbook: High CPU Usage / CPU Throttling

## Symptoms
- CPU usage sustained above 90%
- Service response times increasing (latency spike)
- Logs show: `CPU throttling`, `load average` above core count
- Processes in `D` state (uninterruptible sleep)

## Immediate Actions
1. Identify top CPU consumers: `top -bn1 | head -20` or `htop`
2. Check load average: `uptime`
3. Find specific threads: `ps -eLf | sort -k14 -r | head -20`
4. Check if it's a spike or sustained issue

## Root Cause Investigation
- Recent deployment with inefficient code (infinite loop, regex catastrophe)
- Traffic spike beyond capacity
- Background job / cron task running unexpectedly
- Runaway process or fork bomb
- Database query without index causing full table scan

## Resolution Steps
1. **Immediate**: Identify and kill the runaway process if safe to do so
   ```bash
   kill -9 <PID>
   # or nice down the process
   renice +19 -p <PID>
   ```
2. **Scale out**: Add more instances behind the load balancer
3. **Traffic shedding**: Enable rate limiting if traffic spike is the cause
4. **Rollback**: If a deployment caused it, roll back immediately
   ```bash
   kubectl rollout undo deployment/<deployment-name>
   ```

## Prevention
- Set CPU limits and requests in Kubernetes pod specs
- Load test before deploying CPU-intensive changes
- Set up CPU usage alerts at 75% sustained for 5 minutes

## Escalation
If CPU is caused by a security incident (crypto miner, intrusion), escalate to security team immediately.
