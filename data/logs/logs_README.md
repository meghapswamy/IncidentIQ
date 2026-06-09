# data/logs/

Sample production log files for IncidentIQ demos and testing.

Each file contains realistic log output modelled after the
[Loghub](https://github.com/logpai/loghub) Linux dataset format:
`Month Day HH:MM:SS hostname process[pid]: message`

## Included Files

| File | Incident | Severity |
|---|---|---|
| `linux_oom_sample.log` | OOM kill — kernel terminates httpd due to memory exhaustion | HIGH |
| `linux_disk_full_sample.log` | ENOSPC — MySQL binary log fills disk, cascades to Nginx + app | HIGH |
| `linux_connection_refused_sample.log` | PostgreSQL watchdog kill — ECONNREFUSED across all API endpoints | HIGH |
| `linux_high_cpu_sample.log` | CPU throttle — regex catastrophe introduced in v2.4.1 deployment | HIGH |
| `linux_db_pool_exhausted_sample.log` | DB pool exhausted — deadlock holds all 50/50 connections | HIGH |

## Adding Your Own Logs

Drop any `.log` or `.txt` file here and it appears automatically
in the IncidentIQ file selector on next app restart.

For real-world log datasets, download from:
https://github.com/logpai/loghub
