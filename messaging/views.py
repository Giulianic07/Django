import uuid
from django.http import JsonResponse

from datetime import timedelta

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import GuestProfile, Conversation, Message


def get_guest(request):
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
    if get_guest(request):
        return redirect("messaging:people")

    if request.method == "POST":
        username = request.POST.get("username", "").strip()

        if not username or len(username) > 24:
            messages.error(request, "Choose a username between 1 and 24 characters.")
        elif not username.replace("_", "").isalnum():
            messages.error(request, "Use only letters, numbers, and underscores.")
        elif GuestProfile.objects.filter(username__iexact=username).exists():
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


@require_POST
def start_conversation(request, profile_id):
    guest = get_guest(request)

    if not guest:
        return redirect("messaging:join")

    other_guest = get_object_or_404(GuestProfile, id=profile_id)

    if other_guest == guest:
        return redirect("messaging:people")

    # Reuse an existing conversation between these two visitors.
    for conversation in guest.conversations.all():
        if conversation.participants.count() == 2 and conversation.participants.filter(
            id=other_guest.id
        ).exists():
            return redirect(
                "messaging:chat",
                conversation_id=conversation.id
            )

    conversation = Conversation.objects.create()
    conversation.participants.add(guest, other_guest)

    return redirect("messaging:chat", conversation_id=conversation.id)


def chat(request, conversation_id):
    guest = get_guest(request)

    if not guest:
        return redirect("messaging:join")

    conversation = get_object_or_404(
        Conversation.objects.filter(participants=guest).distinct(),
        id=conversation_id
    )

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

    conversation_messages = conversation.messages.select_related(
        "sender"
    )

    other_guest = conversation.participants.exclude(
        id=guest.id
    ).first()

    return render(request, "messaging/chat.html", {
        "guest": guest,
        "conversation": conversation,
        "chat_messages": conversation_messages,
        "other_guest": other_guest,
    })


def inbox(request):
    guest = get_guest(request)

    if not guest:
        return redirect("messaging:join")

    conversations = guest.conversations.prefetch_related(
        "participants"
    ).order_by("-updated_at")

    return render(request, "messaging/inbox.html", {
        "guest": guest,
        "conversations": conversations,
    })


def leave(request):
    if request.method == "POST":
        guest = get_guest(request)

        if guest:
            guest.delete()

        request.session.flush()

    return redirect("messaging:join")


def heartbeat(request):
    guest = get_guest(request)

    if not guest:
        return JsonResponse({"status": "offline"}, status=401)

    guest.last_seen = timezone.now()
    guest.save(update_fields=["last_seen"])

    return JsonResponse({"status": "online"})