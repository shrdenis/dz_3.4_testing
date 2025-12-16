from django.conf import settings
from rest_framework import serializers

from students.models import Course


class CourseSerializer(serializers.ModelSerializer):

    def validate_students(self, value):
        max_students = getattr(settings, "MAX_STUDENTS_PER_COURSE", None)
        if max_students is not None and len(value) > max_students:
            raise serializers.ValidationError(
                f"Too many students for course, max {max_students}."
            )
        return value

    class Meta:
        model = Course
        fields = ("id", "name", "students")
