"""Tests for exercise library and workout template endpoints."""
from __future__ import annotations


def test_list_exercises(client):
    res = client.get("/api/v1/exercises")
    assert res.status_code == 200
    exercises = res.json()
    assert len(exercises) > 0
    assert "name" in exercises[0]
    assert "category" in exercises[0]


def test_list_exercises_by_category(client):
    res = client.get("/api/v1/exercises?category=strength")
    assert res.status_code == 200
    exercises = res.json()
    assert all(e["category"] == "strength" for e in exercises)


def test_get_exercise(client):
    listing = client.get("/api/v1/exercises").json()
    first_id = listing[0]["id"]
    res = client.get(f"/api/v1/exercises/{first_id}")
    assert res.status_code == 200
    assert res.json()["id"] == first_id


def test_get_exercise_not_found(client):
    res = client.get("/api/v1/exercises/99999")
    assert res.status_code == 404


def test_list_workout_templates(client):
    res = client.get("/api/v1/workout-templates")
    assert res.status_code == 200
    templates = res.json()
    assert len(templates) > 0


def test_list_workout_templates_by_track(client):
    res = client.get("/api/v1/workout-templates?track_id=matkal")
    assert res.status_code == 200
    templates = res.json()
    assert all(t["track_id"] == "matkal" for t in templates)


def test_list_workout_templates_by_phase(client):
    res = client.get("/api/v1/workout-templates?track_id=matkal&phase=Foundation")
    assert res.status_code == 200
    templates = res.json()
    assert all(t["phase"] == "Foundation" for t in templates)


def test_get_workout_template(client):
    listing = client.get("/api/v1/workout-templates").json()
    first_id = listing[0]["id"]
    res = client.get(f"/api/v1/workout-templates/{first_id}")
    assert res.status_code == 200
    assert res.json()["id"] == first_id


def test_get_workout_template_not_found(client):
    res = client.get("/api/v1/workout-templates/99999")
    assert res.status_code == 404
