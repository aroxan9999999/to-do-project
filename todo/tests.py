from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status

from .models import Task, Tag

User = get_user_model()


class TagModelTest(TestCase):
    def test_create_tag(self):
        tag = Tag.objects.create(name="deyls-tag")
        self.assertEqual(str(tag.name), "deyls-tag")
        self.assertTrue(Tag.objects.filter(name="deyls-tag").exists())


class AuthAPITest(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_register_user_and_get_token(self):
        response = self.client.post("/api/auth/register/", {
            "username": "deylsuser",
            "password": "deylspass123",
            "email": "deyls@example.com",
        }, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("token", response.data)


class TaskAPITest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="deyls", password="deyls12345")
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
        self.tag = Tag.objects.create(name="deyls-work")

    def test_create_task(self):
        response = self.client.post("/api/tasks/", {
            "title": "Finish deyls project",
            "description": "do it step by step",
            "status": "todo",
            "due_at": "2025-10-05T10:00:00Z",
            "tags": [self.tag.id],
        }, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Task.objects.count(), 1)
        task = Task.objects.first()
        self.assertEqual(task.title, "Finish deyls project")
