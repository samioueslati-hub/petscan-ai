from tests.helpers import make_test_image


def test_screening_refuses_invalid_image(client, auth_headers):
    response = client.post(
        "/api/v1/predictions/screen",
        headers=auth_headers,
        data={"species": "dog", "body_area": "skin", "symptoms_json": "[]", "pet_id": ""},
        files=[
            ("images", ("not-an-image.txt", b"not an image", "text/plain")),
            ("images", ("not-an-image2.txt", b"not an image", "text/plain")),
            ("images", ("not-an-image3.txt", b"not an image", "text/plain")),
        ],
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "refused"
    assert body["refusal_reason"] == "Uploaded file is not a valid image."
    assert body["urgency"] == "moderate"


def test_screening_high_risk_symptoms_are_high_urgency(client, auth_headers):
    symptoms = '[{"key":"visible_signs","value":"red itchy rash"},{"key":"risk","value":"bleeding and severe pain"}]'
    response = client.post(
        "/api/v1/predictions/screen",
        headers=auth_headers,
        data={"species": "dog", "body_area": "skin", "symptoms_json": symptoms, "pet_id": ""},
        files=[
            ("images", ("skin1.jpg", make_test_image(), "image/jpeg")),
            ("images", ("skin2.jpg", make_test_image(), "image/jpeg")),
            ("images", ("skin3.jpg", make_test_image(), "image/jpeg")),
        ],
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "completed"
    assert body["urgency"] == "high"
    assert body["screening_message"] == "Possible skin inflammation detected."
    assert "veterinarian" in body["recommendation"].lower()


def test_prediction_history_returns_recent_predictions(client, auth_headers):
    symptoms = '[{"key":"visible_signs","value":"red itchy rash"}]'
    screen = client.post(
        "/api/v1/predictions/screen",
        headers=auth_headers,
        data={"species": "dog", "body_area": "skin", "symptoms_json": symptoms, "pet_id": ""},
        files=[
            ("images", ("skin1.jpg", make_test_image(), "image/jpeg")),
            ("images", ("skin2.jpg", make_test_image(), "image/jpeg")),
            ("images", ("skin3.jpg", make_test_image(), "image/jpeg")),
        ],
    )
    assert screen.status_code == 200

    history = client.get("/api/v1/predictions/history", headers=auth_headers)
    assert history.status_code == 200
    items = history.json()
    assert len(items) == 1
    assert items[0]["selected_species"] == "dog"
    assert items[0]["selected_body_area"] == "skin"