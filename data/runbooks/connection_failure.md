# Runbook: Service Connection Failures / Connection Refused

## Symptoms
- Logs show: `Connection refused`, `Connection timed out`, `ECONNREFUSED`
- Health checks failing
- Upstream service returning 502/503
- SSH or TCP connections failing

## Immediate Actions
1. Check if the target service is running: `systemctl status <service>`
2. Verify it's listening on the expected port: `ss -tlnp | grep <port>`
3. Test connectivity: `telnet <host> <port>` or `nc -zv <host> <port>`
4. Check firewall rules: `iptables -L -n` or `ufw status`

## Root Cause Investigation
- Service crashed and is not running
- Service started but not yet ready (slow startup)
- Port conflict — another process took the port
- Network policy blocking traffic (especially in Kubernetes)
- SSL certificate expired causing TLS handshake failure
- DNS resolution failure

## Resolution Steps
1. **Service down**: Restart it
   ```bash
   systemctl restart <service-name>
   # Check if it stays up
   systemctl status <service-name>
   journalctl -u <service-name> -n 50
   ```
2. **Port conflict**: Find what's using the port
   ```bash
   lsof -i :<port>
   kill -9 <conflicting-PID>
   ```
3. **DNS failure**: Check `/etc/resolv.conf` and test with `nslookup`
4. **Certificate expired**: Renew SSL cert via Let's Encrypt or internal CA

## Prevention
- Implement health check endpoints on all services
- Set up TCP connection monitoring
- Certificate expiry alerts 30 days in advance
- Use circuit breakers to handle downstream failures gracefully

## Escalation
Network-level issues escalate to infrastructure team. Application-level to service owner.
