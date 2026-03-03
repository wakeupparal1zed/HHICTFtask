import os
from datetime import datetime, timezone

from flask import Flask, jsonify, make_response, render_template, request

app = Flask(__name__)

FLAG = os.getenv("FLAG", "practice{demo_flag_change_me}")
MAIN_HOST = os.getenv("MAIN_HOST", "challenge.local")
ADMIN_HOST = os.getenv("ADMIN_HOST", "admin.challenge.local")
APP_VERSION = os.getenv("APP_VERSION", "3.4.1")


def parse_host(raw_value: str) -> str:
    if not raw_value:
        return ""
    first_value = raw_value.split(",")[0].strip()
    host = first_value.split(":")[0].strip().lower()
    return host


def get_effective_host(req) -> tuple[str, str]:
    # Intentionally vulnerable logic for CTF: trusts client-controlled forwarded host.
    forwarded_host = req.headers.get("X-Forwarded-Host", "").strip()
    if forwarded_host:
        return parse_host(forwarded_host), "X-Forwarded-Host"
    return parse_host(req.headers.get("Host", "")), "Host"


@app.after_request
def add_response_headers(resp):
    resp.headers["X-App-Cluster"] = "edge-eu-west-1"
    resp.headers["X-Release"] = APP_VERSION
    return resp


@app.route("/")
def index():
    return render_template(
        "index.html",
        main_host=MAIN_HOST,
        admin_host=ADMIN_HOST,
        app_version=APP_VERSION,
    )


@app.route("/about")
def about():
    return render_template(
        "about.html",
        main_host=MAIN_HOST,
        admin_host=ADMIN_HOST,
    )


@app.route("/docs")
def docs():
    hosts = [
        "api.challenge.local",
        "cdn.challenge.local",
        "assets.challenge.local",
        "grafana.challenge.local",
        "sso.challenge.local",
        "edge-internal.challenge.local",
    ]
    return render_template("docs.html", hosts=hosts, main_host=MAIN_HOST)


@app.route("/status")
def status():
    services = [
        {"name": "frontend", "state": "healthy", "host": "challenge.local"},
        {"name": "api-gateway", "state": "healthy", "host": "api.challenge.local"},
        {"name": "control-plane", "state": "healthy", "host": "edge-internal.challenge.local"},
        {"name": "metrics", "state": "degraded", "host": "grafana.challenge.local"},
    ]
    return render_template("status.html", services=services)


@app.route("/admin")
def admin_panel():
    observed_host, source_header = get_effective_host(request)
    if observed_host != ADMIN_HOST:
        return (
            render_template(
                "forbidden.html",
                observed_host=observed_host or "(empty)",
                required_host=ADMIN_HOST,
                source_header=source_header,
            ),
            403,
        )

    issued_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    return render_template(
        "admin.html",
        flag=FLAG,
        observed_host=observed_host,
        source_header=source_header,
        issued_at=issued_at,
    )


@app.route("/api/v1/infra")
def infra_api():
    return jsonify(
        {
            "edge": "nginx",
            "router_mode": "vhost",
            "domains": {
                "public": MAIN_HOST,
                "restricted": "masked",
                "legacy": ["ops.challenge.local", "archive-edge.challenge.local"],
            },
            "note": "Some routing metadata is intentionally masked on public interfaces.",
        }
    )


@app.route("/robots.txt")
def robots():
    body = "\n".join(
        [
            "User-agent: *",
            "Disallow: /private",
        ]
    )
    resp = make_response(body)
    resp.headers["Content-Type"] = "text/plain; charset=utf-8"
    return resp


@app.errorhandler(404)
def not_found(_):
    return render_template("not_found.html"), 404


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
