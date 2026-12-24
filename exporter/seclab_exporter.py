#!/usr/bin/env python3
"""Prometheus exporter for the SOC lab (Cowrie honeypot + Suricata IDS). Standard library only.
Reads the JSON logs read-only and serves gauges on :9101/metrics (cached 50 s)."""
import collections, datetime as dt, glob, ipaddress, json, os, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

LAB = os.environ.get("SECLAB_DIR", "/seclab")
UTC = dt.timezone.utc
WINDOWS = {"1h": 3600, "24h": 86400}
_cache = {"t": 0, "body": b""}


def is_public(ip):
    try:
        a = ipaddress.ip_address(ip)
        return not (a.is_private or a.is_loopback or a in ipaddress.ip_network("100.64.0.0/10"))
    except ValueError:
        return False


def events(pattern, since, must=""):
    for p in sorted(glob.glob(pattern)):
        if os.path.getmtime(p) < since.timestamp():
            continue
        with open(p, errors="replace") as f:
            for line in f:
                if must not in line:
                    continue  # cheap text check before the costly JSON parse
                try:
                    e = json.loads(line)
                    t = dt.datetime.fromisoformat(e["timestamp"].replace("Z", "+00:00"))
                except (ValueError, KeyError):
                    continue
                if t >= since:
                    e["_age"] = (dt.datetime.now(UTC) - t).total_seconds()
                    yield e


def esc(v):
    return str(v).replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ")[:120]


def build():
    since = dt.datetime.now(UTC) - dt.timedelta(seconds=max(WINDOWS.values()))
    hp = collections.Counter(); ids = collections.Counter(); attackers = {w: set() for w in WINDOWS}
    sigs = collections.Counter(); techniques = collections.Counter(); sessions = collections.Counter()
    for e in events(f"{LAB}/cowrie/log/cowrie.json*", since):
        ev = e.get("eventid", "").replace("cowrie.", "")
        for w, sec in WINDOWS.items():
            if e["_age"] <= sec:
                hp[(w, ev)] += 1
                attackers[w].add(e.get("src_ip"))
                if ev == "session.connect":
                    sessions[(w, e.get("protocol", "?"))] += 1
    for e in events(f"{LAB}/suricata/log/eve*.json", since, '"event_type":"alert"'):
        if e.get("event_type") != "alert" or is_public(e.get("dest_ip", "")):
            continue  # skip alerts on the Pi's own outbound traffic
        a = e.get("alert", {})
        for w, sec in WINDOWS.items():
            if e["_age"] <= sec:
                ids[(w, a.get("severity", 3))] += 1
                attackers[w].add(e.get("src_ip"))
        sigs[(a.get("signature_id"), a.get("signature", "?"))] += 1
        for tid in (a.get("metadata", {}) or {}).get("mitre_technique_id", []):
            techniques[tid] += 1
    L = ["# HELP seclab_honeypot_events Cowrie events by type in the window",
         "# TYPE seclab_honeypot_events gauge"]
    L += [f'seclab_honeypot_events{{window="{w}",event="{esc(ev)}"}} {n}' for (w, ev), n in hp.items()]
    L += ["# TYPE seclab_honeypot_sessions gauge"]
    L += [f'seclab_honeypot_sessions{{window="{w}",protocol="{esc(p)}"}} {n}' for (w, p), n in sessions.items()]
    L += ["# HELP seclab_ids_alerts Suricata alerts on inbound/lab traffic by severity (1 = highest)",
          "# TYPE seclab_ids_alerts gauge"]
    L += [f'seclab_ids_alerts{{window="{w}",severity="{s}"}} {n}' for (w, s), n in ids.items()]
    L += ["# TYPE seclab_unique_sources gauge"]
    L += [f'seclab_unique_sources{{window="{w}"}} {len(s)}' for w, s in attackers.items()]
    L += ["# HELP seclab_signature_alerts_24h Top 10 IDS signatures in the last 24 h",
          "# TYPE seclab_signature_alerts_24h gauge"]
    L += [f'seclab_signature_alerts_24h{{sid="{s}",signature="{esc(m)}"}} {n}' for (s, m), n in sigs.most_common(10)]
    L += ["# TYPE seclab_mitre_technique_alerts_24h gauge"]
    L += [f'seclab_mitre_technique_alerts_24h{{technique="{esc(t)}"}} {n}' for t, n in techniques.items()]
    L += ["# TYPE seclab_exporter_last_scrape_timestamp gauge", f"seclab_exporter_last_scrape_timestamp {time.time():.0f}"]
    return ("\n".join(L) + "\n").encode()


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/metrics":
            self.send_response(404); self.end_headers(); return
        if time.time() - _cache["t"] > 50:
            _cache["body"], _cache["t"] = build(), time.time()
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; version=0.0.4")
        self.end_headers()
        self.wfile.write(_cache["body"])

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 9101), H).serve_forever()
