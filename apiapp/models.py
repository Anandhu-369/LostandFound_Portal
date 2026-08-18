from django.db import models
from django.contrib.auth.models import User

# Create your models here.

class Profile(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="profile"
    )

    phone = models.CharField(
        max_length=15,
        blank=True
    )

    profile_image = models.ImageField(
        upload_to="profiles/",
        blank=True,
        null=True
    )

    address = models.TextField(
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    def __str__(self):
        return f"{self.user.username}'s Profile"


class Category(models.Model):
   

    name = models.CharField(
        max_length=100,
        unique=True
    )

    description = models.TextField(
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return self.name


class Item(models.Model):

    ITEM_TYPE_CHOICES = [
    ("LOST", "Lost"),
    ("FOUND", "Found"),
]

    ITEM_STATUS_CHOICES = [
    ("ACTIVE", "Active"),
    ("CLAIMED", "Claimed"),
    ("RESOLVED", "Resolved"),
    ("CLOSED", "Closed"),
]


   
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="items"
    )

    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        related_name="items"
    )

    item_type = models.CharField(
        max_length=10,
        choices=ITEM_TYPE_CHOICES
    )

    title = models.CharField(
        max_length=200
    )

    description = models.TextField()

    location = models.CharField(
        max_length=255
    )

    date_occurred = models.DateField()

    image = models.ImageField(
        upload_to="items/",
        blank=True,
        null=True
    )

    status = models.CharField(
        max_length=20,
        choices=ITEM_STATUS_CHOICES,
        default="ACTIVE"
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    def __str__(self):
        return f"{self.item_type} - {self.title}"


class Claim(models.Model):
    """
    A claim made by a user for an item.
    """

    CLAIM_STATUS_CHOICES = [
    ("PENDING", "Pending"),
    ("APPROVED", "Approved"),
    ("REJECTED", "Rejected"),
]

    item = models.ForeignKey(
        Item,
        on_delete=models.CASCADE,
        related_name="claims"
    )

    claimant = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="claims"
    )

    message = models.TextField()

    status = models.CharField(
        max_length=20,
        choices=CLAIM_STATUS_CHOICES,
        default="PENDING",
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    reviewed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    def __str__(self):
        return f"{self.claimant.username} - {self.item.title}"


class Notification(models.Model):
    """
    Notifications sent to users.
    """

    NOTIFICATION_TYPE_CHOICES = [
        ("CLAIM", "Claim"),
        ("CLAIM_APPROVED", "Claim Approved"),
        ("CLAIM_REJECTED", "Claim Rejected"),
        ("MATCH", "Match"),
        ("STATUS", "Status"),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="notifications"
    )

    title = models.CharField(
        max_length=200
    )

    message = models.TextField()

    notification_type = models.CharField(
        max_length=30,
        choices=NOTIFICATION_TYPE_CHOICES,default="STATUS"
    )

    is_read = models.BooleanField(
        default=False
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"{self.user.username} - {self.title}"



#CHAT-------------------------------------------------------------------------------------

class ChatRoom(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Chat {self.id}"


class ChatParticipant(models.Model):
    chat = models.ForeignKey(
        ChatRoom,
        on_delete=models.CASCADE,
        related_name="participants"
    )

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="chat_participations"
    )

    joined_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["chat", "user"],
                name="unique_chat_participant"
            )
        ]

    def __str__(self):
        return f"{self.user.username} - Chat {self.chat.id}"



class Message(models.Model):

    sender = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="sent_messages"
    )

    chat = models.ForeignKey(
        ChatRoom,
        on_delete=models.CASCADE,
        related_name="messages"
    )

    content = models.TextField(
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    is_read = models.BooleanField(
        default=False
    )

    def __str__(self):
        return f"{self.sender.username} - Chat {self.chat.id}"



class Attachment(models.Model):

    ATTACHMENT_TYPE_CHOICES = [
        ("IMAGE", "Image"),
        ("VIDEO", "Video"),
    ]

    message = models.ForeignKey(
        Message,
        on_delete=models.CASCADE,
        related_name="attachments"
    )

    file = models.FileField(
        upload_to="chat/"
    )

    attachment_type = models.CharField(
        max_length=10,
        choices=ATTACHMENT_TYPE_CHOICES
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"{self.attachment_type} - Message {self.message.id}"