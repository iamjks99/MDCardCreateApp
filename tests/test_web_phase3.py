from pathlib import Path

from fastapi.testclient import TestClient

from backend.api.main import create_app
from backend.core.config import AppSettings


def _make_web_client(tmp_path: Path) -> TestClient:
    settings = AppSettings(
        app_env="test",
        db_mode="sqlite",
        output_dir=tmp_path / "web_out",
        sqlite_path=tmp_path / "web_out" / "web_test.db",
        generator_mode="template",
    )
    return TestClient(create_app(settings))


def test_web_static_serving_and_root_html(tmp_path: Path):
    client = _make_web_client(tmp_path)

    root_res = client.get("/")
    assert root_res.status_code == 200
    assert "text/html" in root_res.headers["content-type"]
    assert "MDCardCreateApp" in root_res.text
    assert "/static/app.js" in root_res.text
    assert "/static/styles.css" in root_res.text
    assert 'id="layoutSplitter"' in root_res.text

    js_res = client.get("/static/app.js")
    assert js_res.status_code == 200
    assert "/api/projects" in js_res.text
    assert "initLayoutSplitter" in js_res.text

    css_res = client.get("/static/styles.css")
    assert css_res.status_code == 200
    assert ".stepper" in css_res.text
    assert "--left-pane-ratio: 60%" in css_res.text


def test_cors_headers_on_preflight_and_api_request(tmp_path: Path):
    client = _make_web_client(tmp_path)

    preflight = client.options(
        "/api/projects",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Content-Type",
        },
    )
    assert preflight.status_code == 200
    assert preflight.headers.get("access-control-allow-origin") == "*"

    api_res = client.get("/api/domains", headers={"Origin": "http://localhost:3000"})
    assert api_res.status_code == 200
    assert api_res.headers.get("access-control-allow-origin") == "*"
