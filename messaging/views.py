
from datetime import timedelta

from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import GuestProfile, Conversation, Message


def get_guest(request):
    if request.user.is_authenticated:
        username = request.user.username[:24]

        guest, created = GuestProfile.objects.get_or_create(
            username=username
        )

        guest.last_seen = timezone.now()
        guest.save(update_fields=["last_seen"])

        request.session["guest_profile_id"] = str(guest.id)
        return guest

    guest_id = request.session.get("guest_profile_id")

    if not guest_id:
        return None

    try:
        guest = GuestProfile.objects.get(id=guest_id)
        guest.last_seen = timezone.now()
        guest.save(update_fields=["last_seen"])
        return guest

    except (GuestProfile.DoesNotExist, ValueError):
        request.session.pop("guest_profile_id", None)
        return None


def join(request):
    if request.user.is_authenticated:
        return redirect("messaging:inbox")

    if get_guest(request):
        return redirect("messaging:people")

    if request.method == "POST":
        username = request.POST.get("username", "").strip()

        if not username or len(username) > 24:
            messages.error(
                request,
                "Choose a username between 1 and 24 characters."
            )

        elif not username.replace("_", "").isalnum():
            messages.error(
                request,
                "Use only letters, numbers, and underscores."
            )

        elif GuestProfile.objects.filter(
            username__iexact=username
        ).exists():
            messages.error(request, "That username is already taken.")

        else:
            guest = GuestProfile.objects.create(username=username)
            request.session["guest_profile_id"] = str(guest.id)
            request.session.set_expiry(60 * 60 * 24 * 30)

            return redirect("messaging:people")

    return render(request, "messaging/join.html")


def people(request):
    guest = get_guest(request)

    if not guest:
        return redirect("messaging:join")

    online_limit = timezone.now() - timedelta(minutes=2)

    profiles = GuestProfile.objects.exclude(
        id=guest.id
    ).filter(
        last_seen__gte=online_limit
    ).order_by("-last_seen")

    return render(request, "messaging/people.html", {
        "guest": guest,
        "profiles": profiles,
        "online_limit": online_limit,
    })


# RESTORED ORIGINAL FUNCTION
@require_POST
def start_conversation(request, profile_id):
    guest = get_guest(request)

    if not guest:
        return redirect("messaging:join")

    other_guest = get_object_or_404(
        GuestProfile,
        id=profile_id
    )

    if other_guest == guest:
        return redirect("messaging:people")

    for conversation in guest.conversations.all():

        if (
            conversation.participants.count() == 2
            and conversation.participants.filter(
                id=other_guest.id
            ).exists()
        ):
            return redirect(
                "messaging:chat",
                conversation_id=conversation.id
            )

    conversation = Conversation.objects.create()

    conversation.participants.add(
        guest,
        other_guest
    )

    return redirect(
        "messaging:chat",
        conversation_id=conversation.id
    )


# CONNECT WITH A PROFESSIONAL
@login_required(login_url="login")
@require_POST
def start_professional_conversation(request, profile_id):
    from comms.views import PROFESSIONALS

    professional = next(
        (
            p for p in PROFESSIONALS
            if p["id"] == profile_id
        ),
        None
    )

    if professional is None:
        messages.error(request, "Professional not found.")
        return redirect("post_list")

    body = request.POST.get("body", "").strip()
    topic = request.POST.get(
        "topic",
        "Career question"
    ).strip()

    if not body:
        messages.error(request, "Please write a message.")
        return redirect("post_list")

    if len(body) > 2000:
        messages.error(request, "Your message is too long.")
        return redirect("post_list")

    sender = get_guest(request)

    recipient, created = GuestProfile.objects.get_or_create(
        username=professional["name"][:24]
    )

    conversation = None

    for existing in sender.conversations.all():

        if (
            existing.participants.count() == 2
            and existing.participants.filter(
                id=recipient.id
            ).exists()
        ):
            conversation = existing
            break

    if conversation is None:
        conversation = Conversation.objects.create()

        conversation.participants.add(
            sender,
            recipient
        )

    Message.objects.create(
        conversation=conversation,
        sender=sender,
        body=f"{topic}\n\n{body}"
    )

    conversation.save()

    return redirect(
        "messaging:chat",
        conversation_id=conversation.id
    )


# MESSAGES LIST
@login_required(login_url="login")
def inbox(request):
    guest = get_guest(request)

    conversations = guest.conversations.prefetch_related(
        "participants"
    ).order_by("-updated_at")

    from comms.views import PROFESSIONALS

    conversation_rows = []

    for conversation in conversations:

        other_person = conversation.participants.exclude(
            id=guest.id
        ).first()

        if not other_person:
            continue

        latest_message = conversation.messages.order_by(
            "-created_at"
        ).first()

        professional = next(
            (
                p for p in PROFESSIONALS
                if p["name"] == other_person.username
            ),
            None
        )

        conversation_rows.append({
            "conversation": conversation,
            "person": other_person,
            "photo": professional["photo"] if professional else None,
            "latest_message": latest_message,
        })

    return render(request, "messaging/inbox.html", {
        "guest": guest,
        "conversation_rows": conversation_rows,
    })


# FULL CHAT PAGE
@login_required(login_url="login")
def chat(request, conversation_id):
    guest = get_guest(request)

    conversation = get_object_or_404(
        Conversation.objects.filter(
            participants=guest
        ).distinct(),
        id=conversation_id
    )

    other_guest = conversation.participants.exclude(
        id=guest.id
    ).first()

    if request.method == "POST":

        body = request.POST.get("body", "").strip()

        if body and len(body) <= 2000:
            Message.objects.create(
                conversation=conversation,
                sender=guest,
                body=body
            )

            conversation.save()

        return redirect(
            "messaging:chat",
            conversation_id=conversation.id
        )

    chat_messages = conversation.messages.select_related(
        "sender"
    ).order_by("created_at")

    from comms.views import PROFESSIONALS

    professional = next(
        (
            p for p in PROFESSIONALS
            if other_guest and p["name"] == other_guest.username
        ),
        None
    )

    return render(request, "messaging/chat.html", {
        "guest": guest,
        "conversation": conversation,
        "chat_messages": chat_messages,
        "other_guest": other_guest,
        "professional": professional,
    })


def leave(request):
    if request.method == "POST":

        guest = get_guest(request)

        if guest and not request.user.is_authenticated:
            guest.delete()

        request.session.pop("guest_profile_id", None)

    return redirect("messaging:join")


def heartbeat(request):
    guest = get_guest(request)

    if not guest:
        return JsonResponse(
            {"status": "offline"},
            status=401
        )

    guest.last_seen = timezone.now()
    guest.save(update_fields=["last_seen"])

    return JsonResponse({"status": "online"})