import io
import app as application


def test_homepage():
    client = application.app.test_client()
    response = client.get("/")
    assert response.status_code == 200


def test_missing_file():
    client = application.app.test_client()
    response = client.post("/api/summarize")
    assert response.status_code == 400


def test_invalid_file():
    client = application.app.test_client()

    data = {
        "file": (io.BytesIO(b"sample data"), "sample.docx")
    }

    response = client.post(
        "/api/summarize",
        data=data,
        content_type="multipart/form-data"
    )

    assert response.status_code == 400


def test_successful_summary(monkeypatch):
    client = application.app.test_client()

    monkeypatch.setattr(
        application,
        "summarize_text",
        lambda text, mode: ("This is a test summary.", 1)
    )

    data = {
        "file": (io.BytesIO(b"This is a test document."), "sample.txt"),
        "mode": "medium"
    }

    response = client.post(
        "/api/summarize",
        data=data,
        content_type="multipart/form-data"
    )

    assert response.status_code == 200

    result = response.get_json()

    assert result["success"] is True
    assert result["summary"] == "This is a test summary."