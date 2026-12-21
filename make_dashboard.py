#!/usr/bin/env python3
"""Generates grafana/dashboards/opi-soc-ops.json (dashboard-as-code)."""
import json, os

pid = [0]


def P(title, kind, exprs, x, y, w, h, unit=None, legend=None, instant=False, extra=None, fmt="time_series", thresholds=None):
    pid[0] += 1
    t = []
    for i, e in enumerate(exprs):
        if isinstance(e, tuple):
            e, lg = e
        else:
            lg = legend
        d = {"refId": chr(65 + i), "expr": e, "datasource": {"type": "prometheus", "uid": "prom"}}
        if lg:
            d["legendFormat"] = lg
        if instant:
            d["instant"] = True; d["range"] = False; d["format"] = fmt
        t.append(d)
    p = {"id": pid[0], "type": kind, "title": title, "gridPos": {"x": x, "y": y, "w": w, "h": h},
         "datasource": {"type": "prometheus", "uid": "prom"}, "targets": t,
         "fieldConfig": {"defaults": {}, "overrides": []}, "options": {}}
    if unit:
        p["fieldConfig"]["defaults"]["unit"] = unit
    if thresholds:
        p["fieldConfig"]["defaults"]["thresholds"] = {"mode": "absolute", "steps": [{"color": c, "value": v} for v, c in thresholds]}
        p["fieldConfig"]["defaults"]["color"] = {"mode": "thresholds"}
    for k, v in (extra or {}).items():
        p[k] = v
    return p


def row(title, y):
    pid[0] += 1
    return {"id": pid[0], "type": "row", "title": title, "collapsed": False, "gridPos": {"x": 0, "y": y, "w": 24, "h": 1}, "panels": []}


FS = 'fstype=~"ext4|xfs|btrfs"'
panels = [
    row("Server health", 0),
    P("CPU temperature", "stat", ["max(node_thermal_zone_temp)"], 0, 1, 4, 4, "celsius", thresholds=[(None, "green"), (70, "orange"), (80, "red")]),
    P("CPU busy", "stat", ['100 - avg(rate(node_cpu_seconds_total{mode="idle"}[2m]))*100'], 4, 1, 4, 4, "percent", thresholds=[(None, "green"), (70, "orange"), (90, "red")]),
    P("RAM available", "stat", ["node_memory_MemAvailable_bytes"], 8, 1, 4, 4, "bytes", thresholds=[(None, "red"), (300e6, "orange"), (700e6, "green")]),
    P("Swap used", "stat", ["node_memory_SwapTotal_bytes - node_memory_SwapFree_bytes"], 12, 1, 4, 4, "bytes", thresholds=[(None, "green"), (2e9, "orange"), (3.3e9, "red")]),
    P("Disk used", "bargauge", [(f"100 - 100*node_filesystem_avail_bytes{{{FS}}}/node_filesystem_size_bytes{{{FS}}}", "{{mountpoint}}")], 16, 1, 8, 4, "percent",
      thresholds=[(None, "green"), (80, "orange"), (90, "red")], extra={"options": {"orientation": "horizontal", "displayMode": "gradient"}}),
    P("CPU temperature and load", "timeseries", [("max(node_thermal_zone_temp)", "temp °C"), ("node_load1*10", "load1 ×10")], 0, 5, 12, 7),
    P("Memory", "timeseries", [("node_memory_MemAvailable_bytes", "available"), ("node_memory_SwapTotal_bytes - node_memory_SwapFree_bytes", "swap used")], 12, 5, 12, 7, "bytes"),
    row("Security (Cowrie honeypot + Suricata IDS)", 12),
    P("Honeypot logins (24 h)", "stat", ['sum(seclab_honeypot_events{window="24h",event=~"login.*"}) or vector(0)'], 0, 13, 4, 4, thresholds=[(None, "green"), (1, "orange"), (50, "red")]),
    P("Attacker commands (24 h)", "stat", ['sum(seclab_honeypot_events{window="24h",event="command.input"}) or vector(0)'], 4, 13, 4, 4, thresholds=[(None, "green"), (1, "red")]),
    P("IDS alerts (24 h)", "stat", ['sum(seclab_ids_alerts{window="24h"}) or vector(0)'], 8, 13, 4, 4, thresholds=[(None, "green"), (1, "orange"), (100, "red")]),
    P("High-severity alerts (24 h)", "stat", ['sum(seclab_ids_alerts{window="24h",severity="1"}) or vector(0)'], 12, 13, 4, 4, thresholds=[(None, "green"), (1, "red")]),
    P("Unique sources (24 h)", "stat", ['seclab_unique_sources{window="24h"}'], 16, 13, 4, 4),
    P("Honeypot sessions (24 h)", "stat", ['sum(seclab_honeypot_sessions{window="24h"}) or vector(0)'], 20, 13, 4, 4),
    P("IDS alerts, last hour, by severity", "timeseries", [('seclab_ids_alerts{window="1h"}', "sev {{severity}}")], 0, 17, 12, 8),
    P("Honeypot events, last hour", "timeseries", [('seclab_honeypot_events{window="1h"}', "{{event}}")], 12, 17, 12, 8),
    P("Top IDS signatures (24 h)", "table", ["sort_desc(seclab_signature_alerts_24h)"], 0, 25, 14, 9, instant=True, fmt="table",
      extra={"transformations": [{"id": "organize", "options": {"excludeByName": {"Time": True, "__name__": True, "instance": True, "job": True},
                                                                  "renameByName": {"Value": "alerts", "sid": "SID", "signature": "Signature"}}}]}),
    P("MITRE ATT&CK techniques (24 h)", "bargauge", [("seclab_mitre_technique_alerts_24h", "{{technique}}")], 14, 25, 10, 9, instant=True,
      extra={"options": {"orientation": "horizontal", "displayMode": "basic"}}),
    row("DevOps (Gitea + CI)", 34),
    P("Repositories", "stat", ["gitea_repositories or vector(0)"], 0, 35, 4, 4),
    P("Users", "stat", ["gitea_users or vector(0)"], 4, 35, 4, 4),
    P("Scrape targets up", "stat", [("up", "{{job}}")], 8, 35, 16, 4, thresholds=[(None, "red"), (1, "green")]),
]
d = {"title": "Orange Pi — Ops + SOC", "uid": "opi-soc-ops", "schemaVersion": 39, "version": 1, "editable": True,
     "time": {"from": "now-6h", "to": "now"}, "refresh": "1m", "tags": ["orangepi", "soc", "homelab"], "panels": panels, "timezone": "browser"}
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "grafana", "dashboards", "opi-soc-ops.json")
json.dump(d, open(out, "w"), indent=1)
print(out, len(panels), "panels")
