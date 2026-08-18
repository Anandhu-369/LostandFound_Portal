from django.contrib.auth.models import User
from django.utils import timezone

from rest_framework import serializers

from .models import (
    Profile,
    Category,
    Item,
    Claim,
    Notification,
    ChatRoom,
    ChatParticipant,
    Message,
    Attachment,
)


# ============================================================
# USER SIGNUP
# ============================================================

class UserSignUpSerializer(serializers.ModelSerializer):

    password = serializers.CharField(
        write_only=True,
        min_length=8
    )

    password2 = serializers.CharField(
        write_only=True
    )

    class Meta:
        model = User

        fields = [
            "username",
            "email",
            "password",
            "password2",
        ]

    def validate_username(self, value):

        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Username is required."
            )

        if User.objects.filter(
            username__iexact=value
        ).exists():

            raise serializers.ValidationError(
                "Username already exists."
            )

        return value

    def validate_email(self, value):

        value = value.strip().lower()

        if not value:
            raise serializers.ValidationError(
                "Email is required."
            )

        if User.objects.filter(
            email__iexact=value
        ).exists():

            raise serializers.ValidationError(
                "Email already exists."
            )

        return value

    def validate(self, attrs):

        if attrs["password"] != attrs["password2"]:

            raise serializers.ValidationError({
                "password2": "Passwords do not match."
            })

        return attrs

    def create(self, validated_data):

        validated_data.pop("password2")

        user = User.objects.create_user(
            **validated_data
        )

        # Automatically create profile
        Profile.objects.create(
            user=user
        )

        return user


# ============================================================
# USER
# ============================================================

class UserSerializer(serializers.ModelSerializer):

    class Meta:
        model = User

        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
        ]

        read_only_fields = [
            "id",
        ]

    def validate_username(self, value):

        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Username cannot be empty."
            )

        queryset = User.objects.filter(
            username__iexact=value
        )

        if self.instance:
            queryset = queryset.exclude(
                pk=self.instance.pk
            )

        if queryset.exists():

            raise serializers.ValidationError(
                "Username already exists."
            )

        return value

    def validate_email(self, value):

        value = value.strip().lower()

        if not value:
            raise serializers.ValidationError(
                "Email address is required."
            )

        queryset = User.objects.filter(
            email__iexact=value
        )

        if self.instance:
            queryset = queryset.exclude(
                pk=self.instance.pk
            )

        if queryset.exists():

            raise serializers.ValidationError(
                "This email address is already in use."
            )

        return value


# ============================================================
# PROFILE
# ============================================================

class ProfileSerializer(serializers.ModelSerializer):

    user = UserSerializer(
        read_only=True
    )

    class Meta:
        model = Profile

        fields = [
            "id",
            "user",
            "phone",
            "profile_image",
            "address",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "user",
            "created_at",
            "updated_at",
        ]

    def validate_phone(self, value):

        if not value:
            return value

        value = value.strip()

        cleaned = (
            value
            .replace(" ", "")
            .replace("-", "")
            .replace("(", "")
            .replace(")", "")
        )

        if cleaned.startswith("+"):
            digits = cleaned[1:]
        else:
            digits = cleaned

        if not digits.isdigit():

            raise serializers.ValidationError(
                "Phone number can contain only digits "
                "and an optional leading +."
            )

        if len(digits) < 10 or len(digits) > 15:

            raise serializers.ValidationError(
                "Phone number must contain between "
                "10 and 15 digits."
            )

        return value


# ============================================================
# CATEGORY
# ============================================================

class CategorySerializer(serializers.ModelSerializer):

    class Meta:
        model = Category

        fields = [
            "id",
            "name",
            "description",
            "created_at",
        ]

        read_only_fields = [
            "id",
            "created_at",
        ]

    def validate_name(self, value):

        value = value.strip()

        if not value:

            raise serializers.ValidationError(
                "Category name cannot be empty."
            )

        if len(value) < 2:

            raise serializers.ValidationError(
                "Category name must contain at least "
                "2 characters."
            )

        queryset = Category.objects.filter(
            name__iexact=value
        )

        if self.instance:
            queryset = queryset.exclude(
                pk=self.instance.pk
            )

        if queryset.exists():

            raise serializers.ValidationError(
                "A category with this name already exists."
            )

        return value


# ============================================================
# ITEM
# ============================================================

class ItemSerializer(serializers.ModelSerializer):

    user = UserSerializer(
        read_only=True
    )

    category_name = serializers.CharField(
        source="category.name",
        read_only=True
    )

    class Meta:
        model = Item

        fields = [
            "id",
            "user",
            "category",
            "category_name",
            "item_type",
            "title",
            "description",
            "location",
            "date_occurred",
            "image",
            "status",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "user",
            "status",
            "category_name",
            "created_at",
            "updated_at",
        ]

    def validate_item_type(self, value):

        valid_types = [
            choice[0]
            for choice in Item.ITEM_TYPE_CHOICES
        ]

        if value not in valid_types:

            raise serializers.ValidationError(
                "Invalid item type."
            )

        return value

    def validate_title(self, value):

        value = value.strip()

        if not value:

            raise serializers.ValidationError(
                "Title cannot be empty."
            )

        if len(value) < 3:

            raise serializers.ValidationError(
                "Title must contain at least 3 characters."
            )

        return value

    def validate_description(self, value):

        value = value.strip()

        if not value:

            raise serializers.ValidationError(
                "Description cannot be empty."
            )

        if len(value) < 5:

            raise serializers.ValidationError(
                "Description must contain at least 5 characters."
            )

        return value

    def validate_location(self, value):

        value = value.strip()

        if not value:

            raise serializers.ValidationError(
                "Location cannot be empty."
            )

        return value

    def validate_date_occurred(self, value):

        if value > timezone.localdate():

            raise serializers.ValidationError(
                "The occurrence date cannot be in the future."
            )

        return value

    def validate_image(self, value):

        if value is None:
            return value

        # Maximum 5 MB
        if value.size > 5 * 1024 * 1024:

            raise serializers.ValidationError(
                "Image size cannot exceed 5 MB."
            )

        allowed_types = [
            "image/jpeg",
            "image/png",
            "image/webp",
        ]

        content_type = getattr(
            value,
            "content_type",
            ""
        )

        if content_type not in allowed_types:

            raise serializers.ValidationError(
                "Only JPEG, PNG and WebP images are allowed."
            )

        return value

    def validate(self, attrs):

        item_type = attrs.get(
            "item_type",
            self.instance.item_type
            if self.instance else None
        )

        category = attrs.get(
            "category",
            self.instance.category
            if self.instance else None
        )

        if not category:

            raise serializers.ValidationError({
                "category": "Category is required."
            })

        if not item_type:

            raise serializers.ValidationError({
                "item_type": "Item type is required."
            })

        return attrs


# ============================================================
# CLAIM
# ============================================================

class ClaimSerializer(serializers.ModelSerializer):

    claimant = UserSerializer(
        read_only=True
    )

    item_title = serializers.CharField(
        source="item.title",
        read_only=True
    )

    class Meta:
        model = Claim

        fields = [
            "id",
            "item",
            "item_title",
            "claimant",
            "message",
            "status",
            "created_at",
            "reviewed_at",
        ]

        read_only_fields = [
            "id",
            "claimant",
            "status",
            "created_at",
            "reviewed_at",
            "item_title",
        ]

    def validate_message(self, value):

        value = value.strip()

        if not value:

            raise serializers.ValidationError(
                "Claim message cannot be empty."
            )

        if len(value) < 5:

            raise serializers.ValidationError(
                "Claim message must contain at least 5 characters."
            )

        return value

    def validate_item(self, value):

        request = self.context.get("request")

        if not request or not request.user.is_authenticated:

            raise serializers.ValidationError(
                "Authentication is required to make a claim."
            )

        # Cannot claim own item
        if value.user_id == request.user.id:

            raise serializers.ValidationError(
                "You cannot claim your own item."
            )

        # Only active items can be claimed
        if value.status != "ACTIVE":

            raise serializers.ValidationError(
                "This item is no longer available for claims."
            )

        # Prevent duplicate pending/approved claims
        queryset = Claim.objects.filter(
            item=value,
            claimant=request.user,
            status__in=[
                "PENDING",
                "APPROVED",
            ],
        )

        if self.instance:

            queryset = queryset.exclude(
                pk=self.instance.pk
            )

        if queryset.exists():

            raise serializers.ValidationError(
                "You have already submitted a claim "
                "for this item."
            )

        return value


# ============================================================
# NOTIFICATION
# ============================================================

class NotificationSerializer(serializers.ModelSerializer):

    class Meta:
        model = Notification

        fields = [
            "id",
            "user",
            "title",
            "message",
            "notification_type",
            "is_read",
            "created_at",
        ]

        read_only_fields = [
            "id",
            "user",
            "title",
            "message",
            "notification_type",
            "created_at",
        ]

    def update(self, instance, validated_data):

        # Users should normally only change is_read.
        if "is_read" in validated_data:

            instance.is_read = validated_data[
                "is_read"
            ]

            instance.save(
                update_fields=["is_read"]
            )

        return instance


# ============================================================
# CHAT ROOM
# ============================================================

class ChatRoomSerializer(serializers.ModelSerializer):

    participants = serializers.SerializerMethodField()

    class Meta:
        model = ChatRoom

        fields = [
            "id",
            "participants",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "participants",
            "created_at",
            "updated_at",
        ]

    def get_participants(self, obj):

        participants = (
            obj.participants
            .select_related("user")
            .all()
        )

        return [
            {
                "id": participant.user.id,
                "username": participant.user.username,
            }
            for participant in participants
        ]


# ============================================================
# CHAT PARTICIPANT
# ============================================================

class ChatParticipantSerializer(serializers.ModelSerializer):

    user = UserSerializer(
        read_only=True
    )

    class Meta:
        model = ChatParticipant

        fields = [
            "id",
            "chat",
            "user",
            "joined_at",
        ]

        read_only_fields = [
            "id",
            "user",
            "joined_at",
        ]

    def validate_chat(self, value):

        request = self.context.get("request")

        if not request or not request.user.is_authenticated:

            raise serializers.ValidationError(
                "Authentication is required."
            )

        # Prevent duplicate membership
        if ChatParticipant.objects.filter(
            chat=value,
            user=request.user
        ).exists():

            raise serializers.ValidationError(
                "You are already a participant in this chat."
            )

        return value


# ============================================================
# MESSAGE
# ============================================================

class MessageSerializer(serializers.ModelSerializer):

    sender = UserSerializer(
        read_only=True
    )

    attachments = serializers.SerializerMethodField()

    class Meta:
        model = Message

        fields = [
            "id",
            "chat",
            "sender",
            "content",
            "attachments",
            "is_read",
            "created_at",
        ]

        read_only_fields = [
            "id",
            "sender",
            "attachments",
            "is_read",
            "created_at",
        ]

    def get_attachments(self, obj):

        return AttachmentSerializer(
            obj.attachments.all(),
            many=True,
            context=self.context
        ).data

    def validate_content(self, value):

        value = value.strip()

        if not value:

            raise serializers.ValidationError(
                "Message content cannot be empty."
            )

        return value

    def validate_chat(self, value):

        request = self.context.get("request")

        if not request or not request.user.is_authenticated:

            raise serializers.ValidationError(
                "Authentication is required."
            )

        is_participant = ChatParticipant.objects.filter(
            chat=value,
            user=request.user
        ).exists()

        if not is_participant:

            raise serializers.ValidationError(
                "You are not a participant in this chat."
            )

        return value


# ============================================================
# ATTACHMENT
# ============================================================

class AttachmentSerializer(serializers.ModelSerializer):

    class Meta:
        model = Attachment

        fields = [
            "id",
            "message",
            "file",
            "attachment_type",
            "created_at",
        ]

        read_only_fields = [
            "id",
            "created_at",
        ]

    def validate_attachment_type(self, value):

        valid_types = [
            choice[0]
            for choice in Attachment.ATTACHMENT_TYPE_CHOICES
        ]

        if value not in valid_types:

            raise serializers.ValidationError(
                "Invalid attachment type."
            )

        return value

    def validate_file(self, value):

        if value is None:

            raise serializers.ValidationError(
                "A file is required."
            )

        # Absolute maximum
        if value.size > 50 * 1024 * 1024:

            raise serializers.ValidationError(
                "File size cannot exceed 50 MB."
            )

        return value

    def validate(self, attrs):

        file = attrs.get("file")
        attachment_type = attrs.get(
            "attachment_type"
        )

        if not file:

            raise serializers.ValidationError({
                "file": "A file is required."
            })

        content_type = getattr(
            file,
            "content_type",
            ""
        )

        # ----------------------------------------------------
        # IMAGE
        # ----------------------------------------------------

        if attachment_type == "IMAGE":

            allowed_types = [
                "image/jpeg",
                "image/png",
                "image/webp",
            ]

            if content_type not in allowed_types:

                raise serializers.ValidationError({
                    "file": (
                        "For IMAGE attachments, only JPEG, "
                        "PNG and WebP files are allowed."
                    )
                })

            if file.size > 5 * 1024 * 1024:

                raise serializers.ValidationError({
                    "file": (
                        "Images cannot exceed 5 MB."
                    )
                })

        # ----------------------------------------------------
        # VIDEO
        # ----------------------------------------------------

        elif attachment_type == "VIDEO":

            allowed_types = [
                "video/mp4",
                "video/webm",
                "video/quicktime",
            ]

            if content_type not in allowed_types:

                raise serializers.ValidationError({
                    "file": (
                        "For VIDEO attachments, only MP4, "
                        "WebM and MOV files are allowed."
                    )
                })

            if file.size > 50 * 1024 * 1024:

                raise serializers.ValidationError({
                    "file": (
                        "Videos cannot exceed 50 MB."
                    )
                })

        return attrs