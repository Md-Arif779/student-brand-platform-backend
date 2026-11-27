
from rest_framework import serializers
from .models import WorkSubmission, SubmissionAttachment


class SubmissionAttachmentSerializer(serializers.ModelSerializer):

    class Meta:
        model = SubmissionAttachment
        fields = [
            "id",
            "file",
            "file_name",
            "uploaded_at",
        ]

        read_only_fields = [
            "id",
            "uploaded_at",
        ]


class WorkSubmissionSerializer(serializers.ModelSerializer):

    contract_number = serializers.CharField(
        source="contract.contract_number",
        read_only=True,
    )

    attachments = SubmissionAttachmentSerializer(
        many=True,
        read_only=True,
    )

    submitted_by_name = serializers.EmailField(
    source="submitted_by.email",
    read_only=True,
)

    reviewed_by_name = serializers.EmailField(
        source="reviewed_by.email",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = WorkSubmission
        fields = [
            "id",
            "contract",
            "contract_number",
            "submitted_by",
            "submitted_by_name",
            "version_number",
            "description",
            "attachments",
            "status",
            "review_note",
            "reviewed_by",
            "reviewed_by_name",
            "submitted_at",
            "reviewed_at",
            "created_at",
            "updated_at",
        ]

        read_only_fields = fields

class WorkSubmissionCreateSerializer(serializers.Serializer):

    description = serializers.CharField(
        required=True,
        allow_blank=False,
    )

class SubmissionAttachmentCreateSerializer(serializers.ModelSerializer):

    class Meta:
        model = SubmissionAttachment
        fields = [
            "file",
            "file_name",
        ]

    def validate_file(self, value):
        if value.size > 10 * 1024 * 1024:
            raise serializers.ValidationError(
                "File size cannot exceed 10 MB."
            )

        return value