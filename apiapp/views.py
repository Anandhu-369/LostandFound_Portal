from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Count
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

        if self.request.user.is_staff:
            return User.objects.all().order_by("-id")

        return User.objects.filter(
            id=self.request.user.id
        )

    def perform_update(self, serializer):

        user = self.get_object()

        # Admin can update any user
        if self.request.user.is_staff:
            serializer.save()
            return

        # Normal user can update only themselves
        if user != self.request.user:
            raise PermissionDenied(
                "You can only update your own account."
            )

        serializer.save()

    def perform_destroy(self, instance):

        if not self.request.user.is_staff:
            raise PermissionDenied(
                "Only administrators can delete users."
            )

        instance.delete()


# ============================================================
# USER SIGNUP
# ============================================================

class UserSignUpView(viewsets.ViewSet):

    """
    Public endpoint for creating a new user.

    POST /signup/
    """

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

        if self.request.user.is_staff:
            return Profile.objects.select_related(
                "user"
            )

        return Profile.objects.filter(
            user=self.request.user
        ).select_related(
            "user"
        )

    def perform_create(self, serializer):

        # Prevent duplicate profiles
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

        profile = self.get_object()

        if self.request.user.is_staff:
            serializer.save()
            return

        if profile.user != self.request.user:
            raise PermissionDenied(
                "You can only update your own profile."
            )

        # Don't allow changing profile owner
        serializer.save(
            user=self.request.user
        )

    def perform_destroy(self, instance):

        if not self.request.user.is_staff:
            raise PermissionDenied(
                "Only administrators can delete profiles."
            )

        instance.delete()


# ============================================================
# CATEGORY
# ============================================================

class CategoryViewSet(viewsets.ModelViewSet):

    queryset = Category.objects.all().order_by("id")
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

        queryset = Item.objects.select_related(
            "user",
            "category"
        )

        # Admin sees all items
        if self.request.user.is_staff:
            return queryset

        # Normal users see only active items
        return queryset.filter(
            status="ACTIVE"
        )

    def perform_create(self, serializer):

        serializer.save(
            user=self.request.user
        )

    def perform_update(self, serializer):

        item = self.get_object()

        # Admin can update any item
        if self.request.user.is_staff:
            serializer.save()
            return

        # Normal user can only update own item
        if item.user != self.request.user:
            raise PermissionDenied(
                "You can only update your own items."
            )

        # Preserve status
        serializer.save(
            user=self.request.user,
            status=item.status
        )

    def perform_destroy(self, instance):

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

        queryset = Claim.objects.select_related(
            "item",
            "claimant",
            "item__user"
        )

        # Admin sees all claims
        if self.request.user.is_staff:
            return queryset

        # User can see:
        # - claims they created
        # - claims made against their items
        return queryset.filter(
            claimant=self.request.user
        ) | queryset.filter(
            item__user=self.request.user
        )

    def perform_create(self, serializer):

        serializer.save(
            claimant=self.request.user,
            status="PENDING"
        )

    # --------------------------------------------------------
    # APPROVE
    # --------------------------------------------------------

    @action(
        detail=True,
        methods=["patch"],
        permission_classes=[permissions.IsAdminUser]
    )
    def approve(self, request, pk=None):

        claim = self.get_object()

        if claim.status != "PENDING":
            return Response(
                {
                    "error": "Only pending claims can be approved."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        claim.status = "APPROVED"
        claim.reviewed_at = timezone.now()

        claim.save(
            update_fields=[
                "status",
                "reviewed_at"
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
    # REJECT
    # --------------------------------------------------------

    @action(
        detail=True,
        methods=["patch"],
        permission_classes=[permissions.IsAdminUser]
    )
    def reject(self, request, pk=None):

        claim = self.get_object()

        if claim.status != "PENDING":
            return Response(
                {
                    "error": "Only pending claims can be rejected."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        claim.status = "REJECTED"
        claim.reviewed_at = timezone.now()

        claim.save(
            update_fields=[
                "status",
                "reviewed_at"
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
    # DELETE
    # --------------------------------------------------------

    def perform_destroy(self, instance):

        # Admin can delete anything
        if self.request.user.is_staff:
            instance.delete()
            return

        # User can delete only their own pending claim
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

        if self.request.user.is_staff:
            return Notification.objects.select_related(
                "user"
            ).order_by("-id")

        return Notification.objects.filter(
            user=self.request.user
        ).order_by("-id")

    def perform_create(self, serializer):

        if not self.request.user.is_staff:
            raise PermissionDenied(
                "Notifications are created by the system."
            )

        serializer.save()

    def perform_update(self, serializer):

        notification = self.get_object()

        # Admin can update anything
        if self.request.user.is_staff:
            serializer.save()
            return

        # Normal user can only update own notification
        if notification.user != self.request.user:
            raise PermissionDenied(
                "You cannot modify this notification."
            )

        serializer.save(
            user=self.request.user
        )

    def perform_destroy(self, instance):

        if self.request.user.is_staff:
            instance.delete()
            return

        if instance.user != self.request.user:
            raise PermissionDenied(
                "You cannot delete this notification."
            )

        instance.delete()

    # --------------------------------------------------------
    # MARK AS READ
    # --------------------------------------------------------

    @action(
        detail=True,
        methods=["patch"],
        permission_classes=[permissions.IsAuthenticated]
    )
    def mark_read(self, request, pk=None):

        notification = self.get_object()

        if (
            not request.user.is_staff
            and notification.user != request.user
        ):
            raise PermissionDenied(
                "You cannot modify this notification."
            )

        notification.is_read = True

        notification.save(
            update_fields=["is_read"]
        )

        return Response(
            {
                "message": "Notification marked as read."
            }
        )


# ============================================================
# CHAT ROOM
# ============================================================

class ChatRoomViewSet(viewsets.ModelViewSet):

    serializer_class = ChatRoomSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):

        if self.request.user.is_staff:

            return ChatRoom.objects.prefetch_related(
                "participants__user"
            )

        return ChatRoom.objects.filter(
            participants__user=self.request.user
        ).distinct().prefetch_related(
            "participants__user"
        )

    # --------------------------------------------------------
    # CREATE ONE-TO-ONE CHAT
    # --------------------------------------------------------

    @transaction.atomic
    def create(self, request, *args, **kwargs):

        other_user_id = request.data.get("user_id")

        if not other_user_id:
            return Response(
                {
                    "error": "user_id is required."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            other_user = User.objects.get(
                id=other_user_id,
                is_active=True
            )
        except User.DoesNotExist:

            return Response(
                {
                    "error": "User does not exist."
                },
                status=status.HTTP_404_NOT_FOUND
            )

        # Prevent self-chat
        if other_user == request.user:
            return Response(
                {
                    "error": "You cannot create a chat with yourself."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # Find existing 1-to-1 chat
        existing_chat = (
            ChatRoom.objects
            .filter(
                participants__user=request.user
            )
            .filter(
                participants__user=other_user
            )
            .annotate(
                participant_count=Count("participants")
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

        # Create chat
        chat = ChatRoom.objects.create()

        ChatParticipant.objects.bulk_create(
            [
                ChatParticipant(
                    chat=chat,
                    user=request.user
                ),
                ChatParticipant(
                    chat=chat,
                    user=other_user
                ),
            ]
        )

        serializer = self.get_serializer(
            chat
        )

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

        if self.request.user.is_staff:

            return ChatParticipant.objects.select_related(
                "user",
                "chat"
            )

        return ChatParticipant.objects.filter(
            user=self.request.user
        ).select_related(
            "user",
            "chat"
        )

    def perform_create(self, serializer):

        chat = serializer.validated_data["chat"]

        # User must be allowed to join this chat.
        # For now, only allow adding themselves.
        serializer.save(
            user=self.request.user
        )

    def perform_destroy(self, instance):

        # Admin can remove anyone
        if self.request.user.is_staff:
            instance.delete()
            return

        # User can leave own chat
        if instance.user == self.request.user:
            instance.delete()
            return

        raise PermissionDenied(
            "You cannot remove another user from a chat."
        )


# ============================================================
# MESSAGE
# ============================================================

class MessageViewSet(viewsets.ModelViewSet):

    serializer_class = MessageSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):

        if self.request.user.is_staff:

            return Message.objects.select_related(
                "sender",
                "chat"
            ).prefetch_related(
                "attachments"
            )

        return Message.objects.filter(
            chat__participants__user=self.request.user
        ).select_related(
            "sender",
            "chat"
        ).prefetch_related(
            "attachments"
        ).distinct()

    def perform_create(self, serializer):

        chat = serializer.validated_data["chat"]

        # Sender must be a chat participant
        if not ChatParticipant.objects.filter(
            chat=chat,
            user=self.request.user
        ).exists():

            raise PermissionDenied(
                "You are not a participant in this chat."
            )

        serializer.save(
            sender=self.request.user
        )

    def perform_update(self, serializer):

        message = self.get_object()

        # Only sender can edit
        if message.sender != self.request.user:

            raise PermissionDenied(
                "You can only edit your own messages."
            )

        serializer.save(
            sender=self.request.user
        )

    def perform_destroy(self, instance):

        # Admin can delete any message
        if self.request.user.is_staff:
            instance.delete()
            return

        # Normal user can delete own message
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

        if self.request.user.is_staff:

            return Attachment.objects.select_related(
                "message",
                "message__sender"
            )

        return Attachment.objects.filter(
            message__chat__participants__user=self.request.user
        ).select_related(
            "message",
            "message__sender"
        ).distinct()

    def perform_create(self, serializer):

        message = serializer.validated_data["message"]

        # User must belong to chat
        if not ChatParticipant.objects.filter(
            chat=message.chat,
            user=self.request.user
        ).exists():

            raise PermissionDenied(
                "You are not a participant in this chat."
            )

        # Only message sender can add attachments
        if message.sender != self.request.user:

            raise PermissionDenied(
                "You can only add attachments to your own messages."
            )

        serializer.save()

    def perform_destroy(self, instance):

        # Admin can delete anything
        if self.request.user.is_staff:
            instance.delete()
            return

        # Sender can delete own attachment
        if instance.message.sender != self.request.user:

            raise PermissionDenied(
                "You can only delete your own attachments."
            )

        instance.delete()