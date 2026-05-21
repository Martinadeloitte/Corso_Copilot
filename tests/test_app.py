"""
Backend tests for the Mergington High School Activities API

Tests follow the AAA (Arrange-Act-Assert) pattern for clarity and consistency.
"""

import pytest
from fastapi.testclient import TestClient
from src.app import app, activities


@pytest.fixture
def client():
    """Create a test client for the FastAPI app"""
    return TestClient(app)


@pytest.fixture(autouse=True)
def reset_activities():
    """Reset activities to default state before each test"""
    # Arrange: Store original state
    original_activities = {
        "Chess Club": {
            "description": "Learn strategies and compete in chess tournaments",
            "schedule": "Fridays, 3:30 PM - 5:00 PM",
            "max_participants": 12,
            "participants": ["michael@mergington.edu", "daniel@mergington.edu"]
        },
        "Programming Class": {
            "description": "Learn programming fundamentals and build software projects",
            "schedule": "Tuesdays and Thursdays, 3:30 PM - 4:30 PM",
            "max_participants": 20,
            "participants": ["emma@mergington.edu", "sophia@mergington.edu"]
        },
        "Gym Class": {
            "description": "Physical education and sports activities",
            "schedule": "Mondays, Wednesdays, Fridays, 2:00 PM - 3:00 PM",
            "max_participants": 30,
            "participants": ["john@mergington.edu", "olivia@mergington.edu"]
        }
    }
    
    # Reset activities before each test
    activities.clear()
    activities.update(original_activities)
    
    yield
    
    # Cleanup after test
    activities.clear()
    activities.update(original_activities)


class TestRootEndpoint:
    """Tests for the root endpoint"""
    
    def test_root_redirects_to_static_index(self, client):
        """Test that root endpoint redirects to static index.html"""
        # Arrange: client fixture provides the test client
        
        # Act: Make request to root endpoint
        response = client.get("/", follow_redirects=False)
        
        # Assert: Verify redirect status and location
        assert response.status_code == 307
        assert response.headers["location"] == "/static/index.html"


class TestGetActivities:
    """Tests for GET /activities endpoint"""
    
    def test_get_all_activities(self, client):
        """Test retrieving all activities"""
        # Arrange: Activities are set up by reset_activities fixture
        
        # Act: Request all activities
        response = client.get("/activities")
        
        # Assert: Verify response
        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 3
        assert "Chess Club" in data
        assert "Programming Class" in data
        assert "Gym Class" in data
    
    def test_activities_structure(self, client):
        """Test that activities have the correct structure"""
        # Arrange: Activities are set up by reset_activities fixture
        
        # Act: Request all activities
        response = client.get("/activities")
        
        # Assert: Verify structure
        data = response.json()
        chess_club = data["Chess Club"]
        assert "description" in chess_club
        assert "schedule" in chess_club
        assert "max_participants" in chess_club
        assert "participants" in chess_club
        assert isinstance(chess_club["participants"], list)


class TestSignupForActivity:
    """Tests for POST /activities/{activity_name}/signup endpoint"""
    
    def test_signup_new_participant(self, client):
        """Test successful signup of a new participant"""
        # Arrange: Set up test data
        activity_name = "Chess Club"
        email = "newstudent@mergington.edu"
        initial_count = len(activities[activity_name]["participants"])
        
        # Act: Sign up for activity
        response = client.post(
            f"/activities/{activity_name}/signup?email={email}"
        )
        
        # Assert: Verify successful signup
        assert response.status_code == 200
        assert response.json()["message"] == f"Signed up {email} for {activity_name}"
        assert email in activities[activity_name]["participants"]
        assert len(activities[activity_name]["participants"]) == initial_count + 1
    
    def test_signup_duplicate_participant(self, client):
        """Test that duplicate signups are prevented"""
        # Arrange: Use existing participant
        activity_name = "Chess Club"
        email = "michael@mergington.edu"
        
        # Act: Attempt duplicate signup
        response = client.post(
            f"/activities/{activity_name}/signup?email={email}"
        )
        
        # Assert: Verify error response
        assert response.status_code == 400
        assert "already signed up" in response.json()["detail"].lower()
    
    def test_signup_nonexistent_activity(self, client):
        """Test signup for activity that doesn't exist"""
        # Arrange: Set up test data for invalid activity
        activity_name = "Nonexistent Activity"
        email = "student@mergington.edu"
        
        # Act: Attempt signup for nonexistent activity
        response = client.post(
            f"/activities/{activity_name}/signup?email={email}"
        )
        
        # Assert: Verify error response
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()


class TestUnregisterFromActivity:
    """Tests for DELETE /activities/{activity_name}/unregister endpoint"""
    
    def test_unregister_existing_participant(self, client):
        """Test successful unregistration of an existing participant"""
        # Arrange: Set up test data
        activity_name = "Chess Club"
        email = "michael@mergington.edu"
        initial_count = len(activities[activity_name]["participants"])
        assert email in activities[activity_name]["participants"]
        
        # Act: Unregister participant
        response = client.delete(
            f"/activities/{activity_name}/unregister?email={email}"
        )
        
        # Assert: Verify successful unregistration
        assert response.status_code == 200
        assert response.json()["message"] == f"Unregistered {email} from {activity_name}"
        assert email not in activities[activity_name]["participants"]
        assert len(activities[activity_name]["participants"]) == initial_count - 1
    
    def test_unregister_non_registered_participant(self, client):
        """Test that unregistering a non-registered participant fails"""
        # Arrange: Set up test data
        activity_name = "Chess Club"
        email = "notregistered@mergington.edu"
        
        # Act: Attempt to unregister non-registered participant
        response = client.delete(
            f"/activities/{activity_name}/unregister?email={email}"
        )
        
        # Assert: Verify error response
        assert response.status_code == 400
        assert "not registered" in response.json()["detail"].lower()
    
    def test_unregister_from_nonexistent_activity(self, client):
        """Test unregister from activity that doesn't exist"""
        # Arrange: Set up test data for invalid activity
        activity_name = "Nonexistent Activity"
        email = "student@mergington.edu"
        
        # Act: Attempt unregister from nonexistent activity
        response = client.delete(
            f"/activities/{activity_name}/unregister?email={email}"
        )
        
        # Assert: Verify error response
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()


class TestSignupAndUnregisterFlow:
    """Integration tests for complete signup and unregister flow"""
    
    def test_complete_signup_unregister_flow(self, client):
        """Test complete flow: signup -> verify -> unregister -> verify"""
        # Arrange: Set up test data
        activity_name = "Programming Class"
        email = "flowtest@mergington.edu"
        
        # Act & Assert: Sign up
        signup_response = client.post(
            f"/activities/{activity_name}/signup?email={email}"
        )
        assert signup_response.status_code == 200
        assert email in activities[activity_name]["participants"]
        
        # Act & Assert: Verify participant is listed
        get_response = client.get("/activities")
        assert email in get_response.json()[activity_name]["participants"]
        
        # Act & Assert: Unregister
        unregister_response = client.delete(
            f"/activities/{activity_name}/unregister?email={email}"
        )
        assert unregister_response.status_code == 200
        assert email not in activities[activity_name]["participants"]
        
        # Act & Assert: Verify participant is no longer listed
        final_response = client.get("/activities")
        assert email not in final_response.json()[activity_name]["participants"]
