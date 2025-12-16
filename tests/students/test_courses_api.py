import pytest
from django.urls import reverse

from students.models import Course


@pytest.mark.django_db
def test_get_first_course(api_client, course_factory):
    course = course_factory()

    url = reverse("courses-detail", args=[course.id])
    response = api_client.get(url)

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == course.id
    assert data["name"] == course.name


@pytest.mark.django_db
def test_get_courses_list(api_client, course_factory):
    courses = course_factory(_quantity=3)

    url = reverse("courses-list")
    response = api_client.get(url)

    assert response.status_code == 200
    data = response.json()
    assert len(data) == len(courses)
    returned_names = {item["name"] for item in data}
    expected_names = {course.name for course in courses}
    assert returned_names == expected_names


@pytest.mark.django_db
def test_filter_courses_by_id(api_client, course_factory):
    courses = course_factory(_quantity=3)
    target_course = courses[1]

    url = reverse("courses-list")
    response = api_client.get(url, data={"id": target_course.id})

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == target_course.id
    assert data[0]["name"] == target_course.name


@pytest.mark.django_db
def test_filter_courses_by_name(api_client, course_factory):
    target_course = course_factory(name="Python 101")
    course_factory(name="Django 101")

    url = reverse("courses-list")
    response = api_client.get(url, data={"name": target_course.name})

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == target_course.id
    assert data[0]["name"] == target_course.name


@pytest.mark.django_db
def test_create_course(api_client):
    payload = {"name": "New Course"}

    url = reverse("courses-list")
    response = api_client.post(url, data=payload, format="json")

    assert response.status_code == 201
    data = response.json()
    assert Course.objects.filter(id=data["id"], name=payload["name"]).exists()


@pytest.mark.django_db
def test_update_course(api_client, course_factory):
    course = course_factory(name="Initial Name")
    payload = {"name": "Updated Name"}

    url = reverse("courses-detail", args=[course.id])
    response = api_client.patch(url, data=payload, format="json")

    assert response.status_code == 200
    course.refresh_from_db()
    assert course.name == payload["name"]


@pytest.mark.django_db
def test_delete_course(api_client, course_factory):
    course = course_factory()

    url = reverse("courses-detail", args=[course.id])
    response = api_client.delete(url)

    assert response.status_code == 204
    assert not Course.objects.filter(id=course.id).exists()


@pytest.mark.django_db
@pytest.mark.parametrize(
    "max_students,students_count,expected_status",
    (
        (1, 2, 400),  # превышаем лимит
        (2, 2, 201),  # в пределах лимита
    ),
)
def test_course_students_limit(
    api_client, student_factory, settings, max_students, students_count, expected_status
):
    settings.MAX_STUDENTS_PER_COURSE = max_students
    students = student_factory(_quantity=students_count)

    url = reverse("courses-list")
    payload = {
        "name": "Limited Course",
        "students": [student.id for student in students],
    }
    response = api_client.post(url, data=payload, format="json")

    assert response.status_code == expected_status
    if expected_status == 201:
        data = response.json()
        course = Course.objects.get(id=data["id"])
        assert course.students.count() == students_count
    else:
        assert "students" in response.json()
