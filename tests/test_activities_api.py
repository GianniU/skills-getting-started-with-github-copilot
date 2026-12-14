import pytest
from fastapi.testclient import TestClient

from src.app import activities, app


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def test_activity(monkeypatch):
    activity_name = "Test Activity"
    activity_details = {
        "description": "An activity used by API tests",
        "schedule": "Mondays at 3:00 PM",
        "max_participants": 3,
        "participants": [],
    }
    monkeypatch.setitem(activities, activity_name, activity_details)
    return activity_name, activity_details


def test_get_activities_returns_data_without_caching(client, test_activity):
    # Arrange
    activity_name, activity_details = test_activity

    # Act
    response = client.get("/activities")

    # Assert
    assert response.status_code == 200
    assert response.json()[activity_name] == activity_details
    assert response.headers["cache-control"] == "no-store"


def test_signup_adds_participant_and_is_visible_in_activity_list(client, test_activity):
    # Arrange
    activity_name, activity_details = test_activity
    email = "student@example.com"

    # Act
    signup_response = client.post(
        f"/activities/{activity_name}/signup",
        params={"email": email},
    )
    activities_response = client.get("/activities")

    # Assert
    assert signup_response.status_code == 200
    assert signup_response.json()["message"] == f"Signed up {email} for {activity_name}"
    assert activities_response.json()[activity_name]["participants"] == [email]
    assert activity_details["participants"] == [email]


def test_signup_returns_404_for_unknown_activity(client):
    # Arrange
    activity_name = "Unknown Activity"

    # Act
    response = client.post(
        f"/activities/{activity_name}/signup",
        params={"email": "student@example.com"},
    )

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_signup_returns_400_when_student_is_already_registered(client, test_activity):
    # Arrange
    activity_name, activity_details = test_activity
    email = "student@example.com"
    activity_details["participants"].append(email)

    # Act
    response = client.post(
        f"/activities/{activity_name}/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 400
    assert response.json()["detail"] == "Student already signed up for this activity"
    assert activity_details["participants"] == [email]


def test_unregister_removes_all_matching_participant_entries(client, test_activity):
    # Arrange
    activity_name, activity_details = test_activity
    email = "student@example.com"
    activity_details["participants"] = [email, "other@example.com", email]

    # Act
    response = client.delete(
        f"/activities/{activity_name}/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 200
    assert response.json()["message"] == f"Unregistered {email} from {activity_name}"
    assert activity_details["participants"] == ["other@example.com"]


def test_unregister_returns_404_for_unknown_activity(client):
    # Arrange
    activity_name = "Unknown Activity"

    # Act
    response = client.delete(
        f"/activities/{activity_name}/signup",
        params={"email": "student@example.com"},
    )

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_unregister_returns_404_when_student_is_not_registered(client, test_activity):
    # Arrange
    activity_name, _ = test_activity
    email = "student@example.com"

    # Act
    response = client.delete(
        f"/activities/{activity_name}/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Student is not signed up for this activity"
