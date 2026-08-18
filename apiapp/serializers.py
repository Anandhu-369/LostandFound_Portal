from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Q, Count
from django.utils import timezone

from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .models import *
from .serializers import *


# ============================================================
# USER
# ============================================================

class UserViewSet(viewsets.ModelViewSet):

    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """
        Admin:
            Can see all users.

        Normal user:
            Can only see their own account.
        """

        if self.request.user.is_staff:
            return User.objects.all()

        return User.objects.filter(
            pk=self.request.user.pk
        )

    def perform_update(self, serializer):
        """
        Admin can update any user.

        Normal users can only update themselves.
        """

        user = self.get_object()

        if not self.request.user.is_staff:
            if user != self.request.user:
                raise PermissionDenied(
                    "You can only update your own account."
                )

        serializer.save()

    def perform_destroy(self, instance):
        """
        Only administrators can delete users.
        """

        if not self.request.user.is_staff:
            raise PermissionDenied(
                "Only administrators can delete users."
            )

        instance.delete()


# ============================================================
# USER SIGNUP
# ============================================================

class UserSignUpView(viewsets.ViewSet):

    permission_classes = [AllowAny]

    def create(self, request):
        serializer = UserSignUpSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        user = serializer.save()

        return Response(
            {
                "message": "User registered successfully.",
                "user": {
                    "id": user.id,
                    "username": user.username,
                    "email": user.email,
                }
            },
            status=status.HTTP_201_CREATED
        )


# ============================================================
# PROFILE
# ============================================================

class ProfileViewSet(viewsets.ModelViewSet):

    serializer_class = ProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """
        Admin:
            All profiles.

        Normal user:
            Own profile only.
        """

        queryset = Profile.objects.select_related(
            "user"
        )

        if self.request.user.is_staff:
            return queryset

        return queryset.filter(
            user=self.request.user
        )

    def perform_create(self, serializer):
        """
        A normal user can only create a profile for themselves.
        """

        if Profile.objects.filter(
            user=self.request.user
        ).exists():

            raise PermissionDenied(
                "You already have a profile."
            )

        serializer.save(
            user=self.request.user
        )

    def perform_update(self, serializer):
        """
        Admin can update any profile.

        Normal users can update only their own profile.
        """

        profile = self.get_object()

        if not self.request.user.is_staff:
            if profile.user != self.request.user:
                raise PermissionDenied(
                    "You can only update your own profile."
                )

        serializer.save()

    def perform_destroy(self, instance):
        """
        Profiles cannot be deleted by normal users.
        """

        if not self.request.user.is_staff:
            raise PermissionDenied(
                "Only administrators can delete profiles."
            )

        instance.delete()


# ============================================================
# CATEGORY
# ============================================================

class CategoryViewSet(viewsets.ModelViewSet):

    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):

        if not self.request.user.is_staff:
            raise PermissionDenied(
                "Only administrators can create categories."
            )

        serializer.save()

    def perform_update(self, serializer):

        if not self.request.user.is_staff:
            raise PermissionDenied(
                "Only administrators can update categories."
            )

        serializer.save()

    def perform_destroy(self, instance):

        if not self.request.user.is_staff:
            raise PermissionDenied(
                "Only administrators can delete categories."
            )

        instance.delete()


# ============================================================
# ITEM
# ============================================================

class ItemViewSet(viewsets.ModelViewSet):

    serializer_class = ItemSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """
        Admin:
            Can see all items.

        Normal users:
            Can see active items.

        select_related avoids unnecessary database queries.
        """

        queryset = Item.objects.select_related(
            "user",
            "category"
        )

        if self.request.user.is_staff:
            return queryset

        return queryset.filter(
            status="ACTIVE"
        )

    def perform_create(self, serializer):
        """
        The logged-in user automatically becomes the owner.
        """

        serializer.save(
            user=self.request.user
        )

    def perform_update(self, serializer):
        """
        Admin:
            Can update any item.

        Normal user:
            Can only update their own item.

        Item status cannot be changed by normal users.
        """

        item = self.get_object()

        if self.request.user.is_staff:
            serializer.save()
            return

        if item.user != self.request.user:
            raise PermissionDenied(
                "You can only update your own items."
            )

        # Keep the existing status.
        serializer.save(
            status=item.status
        )

    def perform_destroy(self, instance):
        """
        Admin can delete any item.

        Normal users can delete only their own item.
        """

        if self.request.user.is_staff:
            instance.delete()
            return

        if instance.user != self.request.user:
            raise PermissionDenied(
                "You can only delete your own items."
            )

        instance.delete()


# ============================================================
# CLAIM
# ============================================================

class ClaimViewSet(viewsets.ModelViewSet):

    serializer_class = ClaimSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """
        Admin:
            All claims.

        Normal user:
            - Claims they submitted.
            - Claims submitted against their items.
        """

        queryset = Claim.objects.select_related(
            "item",
            "claimant",
            "item__user"
        )

        if self.request.user.is_staff:
            return queryset

        return queryset.filter(
            Q(claimant=self.request.user)
            | Q(item__user=self.request.user)
        ).distinct()

    def perform_create(self, serializer):
        """
        Claimant is always the logged-in user.
        """

        serializer.save(
            claimant=self.request.user
        )

    # --------------------------------------------------------
    # APPROVE CLAIM
    # --------------------------------------------------------

    @action(
        detail=True,
        methods=["patch"],
        permission_classes=[permissions.IsAdminUser]
    )
    @transaction.atomic
    def approve(self, request, pk=None):

        claim = self.get_object()

        if claim.status != "PENDING":
            return Response(
                {
                    "error": (
                        "Only pending claims "
                        "can be approved."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        claim.status = "APPROVED"
        claim.reviewed_at = timezone.now()

        claim.save(
            update_fields=[
                "status",
                "reviewed_at",
            ]
        )

        return Response(
            {
                "message": "Claim approved successfully.",
                "claim_id": claim.id,
                "status": claim.status,
                "reviewed_at": claim.reviewed_at,
            },
            status=status.HTTP_200_OK
        )

    # --------------------------------------------------------
    # REJECT CLAIM
    # --------------------------------------------------------

    @action(
        detail=True,
        methods=["patch"],
        permission_classes=[permissions.IsAdminUser]
    )
    @transaction.atomic
    def reject(self, request, pk=None):

        claim = self.get_object()

        if claim.status != "PENDING":
            return Response(
                {
                    "error": (
                        "Only pending claims "
                        "can be rejected."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        claim.status = "REJECTED"
        claim.reviewed_at = timezone.now()

        claim.save(
            update_fields=[
                "status",
                "reviewed_at",
            ]
        )

        return Response(
            {
                "message": "Claim rejected successfully.",
                "claim_id": claim.id,
                "status": claim.status,
                "reviewed_at": claim.reviewed_at,
            },
            status=status.HTTP_200_OK
        )

    # --------------------------------------------------------
    # UPDATE
    # --------------------------------------------------------

    def perform_update(self, serializer):
        """
        Claims should be reviewed using:

            PATCH /claims/<id>/approve/
            PATCH /claims/<id>/reject/

        Normal users should not modify claims directly.
        """

        if not self.request.user.is_staff:
            raise PermissionDenied(
                "Only administrators can update claims."
            )

        serializer.save(
            reviewed_at=timezone.now()
        )

    # --------------------------------------------------------
    # DELETE
    # --------------------------------------------------------

    def perform_destroy(self, instance):

        if self.request.user.is_staff:
            instance.delete()
            return

        if (
            instance.claimant == self.request.user
            and instance.status == "PENDING"
        ):
            instance.delete()
            return

        raise PermissionDenied(
            "You can only delete your own pending claims."
        )


# ============================================================
# NOTIFICATION
# ============================================================

class NotificationViewSet(viewsets.ModelViewSet):

    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):

        queryset = Notification.objects.select_related(
            "user"
        )

        if self.request.user.is_staff:
            return queryset

        return queryset.filter(
            user=self.request.user
        )

    def perform_create(self, serializer):
        """
        Normal users cannot create notifications.

        Admin can create notifications.

        NOTE:
        Your NotificationSerializer currently has `user`
        as read_only. Therefore an admin cannot choose the
        target user through the serializer.

        If notifications are created internally by your
        application, this is fine.
        """

        if not self.request.user.is_staff:
            raise PermissionDenied(
                "Notifications are created by the system."
            )

        serializer.save()

    def perform_update(self, serializer):

        notification = self.get_object()

        if self.request.user.is_staff:
            serializer.save()
            return

        if notification.user != self.request.user:
            raise PermissionDenied(
                "You cannot modify this notification."
            )

        serializer.save()

    def perform_destroy(self, instance):

        if self.request.user.is_staff:
            instance.delete()
            return

        if instance.user != self.request.user:
            raise PermissionDenied(
                "You cannot delete this notification."
            )

        instance.delete()


# ============================================================
# CHAT ROOM
# ============================================================

class ChatRoomViewSet(viewsets.ModelViewSet):

    serializer_class = ChatRoomSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):

        queryset = ChatRoom.objects.prefetch_related(
            "participants__user"
        )

        if self.request.user.is_staff:
            return queryset

        return queryset.filter(
            participants__user=self.request.user
        ).distinct()

    # --------------------------------------------------------
    # CREATE CHAT
    # --------------------------------------------------------

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        """
        Creates a private two-user chat.

        Request:

        {
            "user_id": 5
        }

        If a chat already exists between these users,
        the existing chat is returned instead of creating
        a duplicate.
        """

        other_user_id = request.data.get("user_id")

        if not other_user_id:
            return Response(
                {
                    "error": "user_id is required."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            other_user_id = int(other_user_id)
        except (TypeError, ValueError):
            return Response(
                {
                    "error": "user_id must be a valid integer."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            other_user = User.objects.get(
                pk=other_user_id,
                is_active=True
            )
        except User.DoesNotExist:
            return Response(
                {
                    "error": "User does not exist."
                },
                status=status.HTTP_404_NOT_FOUND
            )

        if other_user == request.user:
            return Response(
                {
                    "error": (
                        "You cannot create a chat "
                        "with yourself."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # ----------------------------------------------------
        # Find existing two-person chat
        # ----------------------------------------------------

        existing_chat = (
            ChatRoom.objects
            .filter(
                participants__user=request.user
            )
            .filter(
                participants__user=other_user
            )
            .annotate(
                participant_count=Count(
                    "participants",
                    distinct=True
                )
            )
            .filter(
                participant_count=2
            )
            .first()
        )

        if existing_chat:

            serializer = self.get_serializer(
                existing_chat
            )

            return Response(
                serializer.data,
                status=status.HTTP_200_OK
            )

        # ----------------------------------------------------
        # Create chat
        # ----------------------------------------------------

        chat = ChatRoom.objects.create()

        ChatParticipant.objects.create(
            chat=chat,
            user=request.user
        )

        ChatParticipant.objects.create(
            chat=chat,
            user=other_user
        )

        serializer = self.get_serializer(chat)

        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED
        )

    # --------------------------------------------------------
    # DELETE CHAT
    # --------------------------------------------------------

    def perform_destroy(self, instance):

        if not self.request.user.is_staff:
            raise PermissionDenied(
                "Only administrators can delete chat rooms."
            )

        instance.delete()


# ============================================================
# CHAT PARTICIPANT
# ============================================================

class ChatParticipantViewSet(viewsets.ModelViewSet):

    serializer_class = ChatParticipantSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):

        queryset = ChatParticipant.objects.select_related(
            "user",
            "chat"
        )

        if self.request.user.is_staff:
            return queryset

        return queryset.filter(
            user=self.request.user
        )

    # --------------------------------------------------------
    # CREATE
    # --------------------------------------------------------

    def perform_create(self, serializer):
        """
        Normal users can only add themselves.

        The user field is read-only in your serializer,
        so serializer.save() automatically uses the logged-in
        user here.
        """

        serializer.save(
            user=self.request.user
        )

    # --------------------------------------------------------
    # UPDATE
    # --------------------------------------------------------

    def perform_update(self, serializer):
        """
        Prevent normal users from moving themselves between
        chats by modifying the chat field.
        """

        participant = self.get_object()

        if not self.request.user.is_staff:
            raise PermissionDenied(
                "You cannot modify your chat membership."
            )

        serializer.save()

    # --------------------------------------------------------
    # DELETE / LEAVE CHAT
    # --------------------------------------------------------

    def perform_destroy(self, instance):

        if self.request.user.is_staff:
            instance.delete()
            return

        if instance.user != self.request.user:
            raise PermissionDenied(
                "You cannot remove another user from a chat."
            )

        instance.delete()


# ============================================================
# MESSAGE
# ============================================================

class MessageViewSet(viewsets.ModelViewSet):

    serializer_class = MessageSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):

        queryset = Message.objects.select_related(
            "sender",
            "chat"
        ).prefetch_related(
            "attachments"
        )

        if self.request.user.is_staff:
            return queryset

        return queryset.filter(
            chat__participants__user=self.request.user
        ).distinct()

    # --------------------------------------------------------
    # CREATE
    # --------------------------------------------------------

    def perform_create(self, serializer):

        chat = serializer.validated_data["chat"]

        is_participant = ChatParticipant.objects.filter(
            chat=chat,
            user=self.request.user
        ).exists()

        if not is_participant:
            raise PermissionDenied(
                "You are not a participant in this chat."
            )

        serializer.save(
            sender=self.request.user
        )

    # --------------------------------------------------------
    # UPDATE
    # --------------------------------------------------------

    def perform_update(self, serializer):

        message = self.get_object()

        # Admin can update any message.
        if self.request.user.is_staff:
            serializer.save()
            return

        # Only sender can edit.
        if message.sender != self.request.user:
            raise PermissionDenied(
                "You can only edit your own messages."
            )

        # Prevent moving the message to another chat.
        serializer.save(
            chat=message.chat
        )

    # --------------------------------------------------------
    # DELETE
    # --------------------------------------------------------

    def perform_destroy(self, instance):

        if self.request.user.is_staff:
            instance.delete()
            return

        if instance.sender != self.request.user:
            raise PermissionDenied(
                "You can only delete your own messages."
            )

        instance.delete()


# ============================================================
# ATTACHMENT
# ============================================================

class AttachmentViewSet(viewsets.ModelViewSet):

    serializer_class = AttachmentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):

        queryset = Attachment.objects.select_related(
            "message",
            "message__sender",
            "message__chat"
        )

        if self.request.user.is_staff:
            return queryset

        return queryset.filter(
            message__chat__participants__user=self.request.user
        ).distinct()

    # --------------------------------------------------------
    # CREATE
    # --------------------------------------------------------

    def perform_create(self, serializer):

        message = serializer.validated_data["message"]

        # User must belong to the chat.
        is_participant = ChatParticipant.objects.filter(
            chat=message.chat,
            user=self.request.user
        ).exists()

        if not is_participant:
            raise PermissionDenied(
                "You are not a participant in this chat."
            )

        # Only message sender can attach files.
        if message.sender != self.request.user:
            raise PermissionDenied(
                "You can only add attachments "
                "to your own messages."
            )

        serializer.save()

    # --------------------------------------------------------
    # UPDATE
    # --------------------------------------------------------

    def perform_update(self, serializer):

        attachment = self.get_object()

        # Admin can update any attachment.
        if self.request.user.is_staff:
            serializer.save()
            return

        # Only message sender can modify attachment.
        if attachment.message.sender != self.request.user:
            raise PermissionDenied(
                "You can only modify your own attachments."
            )

        # Do not allow attachment to be moved to another
        # message.
        serializer.save(
            message=attachment.message
        )

    # --------------------------------------------------------
    # DELETE
    # --------------------------------------------------------

    def perform_destroy(self, instance):

        if self.request.user.is_staff:
            instance.delete()
            return

        if instance.message.sender != self.request.user:
            raise PermissionDenied(
                "You can only delete your own attachments."
            )

        instance.delete()