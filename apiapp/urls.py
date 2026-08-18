from django.urls import path, include

from rest_framework.routers import DefaultRouter

from .views import *

# ============================================================
# API ROUTER
# ============================================================

router = DefaultRouter()

router.register(
    r"users",
    UserViewSet,
    basename="users"
)

router.register(
    r"profiles",
    ProfileViewSet,
    basename="profiles"
)

router.register(
    r"categories",
    CategoryViewSet,
    basename="categories"
)

router.register(
    r"items",
    ItemViewSet,
    basename="items"
)

router.register(
    r"claims",
    ClaimViewSet,
    basename="claims"
)

router.register(
    r"notifications",
    NotificationViewSet,
    basename="notifications"
)

router.register(
    r"chats",
    ChatRoomViewSet,
    basename="chats"
)

router.register(
    r"chat-participants",
    ChatParticipantViewSet,
    basename="chat-participants"
)

router.register(
    r"messages",
    MessageViewSet,
    basename="messages"
)

router.register(
    r"attachments",
    AttachmentViewSet,
    basename="attachments"
)


# ============================================================
# URL PATTERNS
# ============================================================

urlpatterns = [

    # User registration
    path(
        "signup/",
        UserSignUpView.as_view({
            "post": "create"
        }),
        name="signup"
    ),

    # All ViewSet routes
    path(
        "",
        include(router.urls)
    ),
]