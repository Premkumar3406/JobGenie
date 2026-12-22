import json

from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_http_methods

from .models import ChatMessage, Conversation
from .permissions import authenticated_customer, is_admin_request
from .services import generate_answer


MAX_MESSAGE_LENGTH = 2000


def _json_body(request):
    try:
        payload = json.loads(request.body or b"{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None, JsonResponse(
            {"error": "Request body must contain valid JSON."},
            status=400,
        )
    if not isinstance(payload, dict):
        return None, JsonResponse(
            {"error": "Request body must be a JSON object."},
            status=400,
        )
    return payload, None


def _conversation_for_customer(request, customer):
    raw_id = request.GET.get("conversation_id")
    if not raw_id:
        return customer.ai_conversations.first()
    if not raw_id.isdecimal() or int(raw_id) < 1:
        return None
    return get_object_or_404(
        Conversation,
        id=int(raw_id),
        customer=customer,
    )


@require_http_methods(["POST"])
def message(request):
    customer, error = authenticated_customer(request)
    if error:
        return error

    payload, error = _json_body(request)
    if error:
        return error
    question = payload.get("message")
    if not isinstance(question, str) or not question.strip():
        return JsonResponse(
            {"error": "A non-empty message is required."},
            status=400,
        )
    question = question.strip()
    if len(question) > MAX_MESSAGE_LENGTH:
        return JsonResponse(
            {"error": f"Messages must be {MAX_MESSAGE_LENGTH} characters or fewer."},
            status=400,
        )

    conversation_id = payload.get("conversation_id")
    if conversation_id is not None and (
        isinstance(conversation_id, bool)
        or not isinstance(conversation_id, int)
        or conversation_id < 1
    ):
        return JsonResponse({"error": "Invalid conversation_id."}, status=400)

    if conversation_id is None:
        conversation = Conversation.objects.create(customer=customer)
    else:
        conversation = get_object_or_404(
            Conversation,
            id=conversation_id,
            customer=customer,
        )

    prior_questions = " ".join(
        conversation.messages.filter(role=ChatMessage.Role.USER)
        .order_by("-created_at")
        .values_list("content", flat=True)[:8]
    )
    ChatMessage.objects.create(
        conversation=conversation,
        role=ChatMessage.Role.USER,
        content=question,
    )

    is_admin = is_admin_request(request, customer)
    answer, intent = generate_answer(
        question,
        customer,
        is_admin,
        prior_questions=prior_questions,
    )
    ChatMessage.objects.create(
        conversation=conversation,
        role=ChatMessage.Role.ASSISTANT,
        content=answer,
    )
    conversation.save(update_fields=["updated_at"])
    return JsonResponse({
        "answer": answer,
        "intent": intent,
        "conversation_id": conversation.id,
        "role": "admin" if is_admin else "job_seeker",
    })


@require_http_methods(["GET", "DELETE"])
def history(request):
    customer, error = authenticated_customer(request)
    if error:
        return error

    if request.method == "DELETE":
        deleted, _ = Conversation.objects.filter(customer=customer).delete()
        return JsonResponse({"deleted_conversations": deleted})

    raw_conversation_id = request.GET.get("conversation_id")
    if raw_conversation_id and (
        not raw_conversation_id.isascii()
        or not raw_conversation_id.isdecimal()
        or len(raw_conversation_id) > 12
        or int(raw_conversation_id) < 1
    ):
        return JsonResponse({"error": "Invalid conversation_id."}, status=400)

    conversation = _conversation_for_customer(request, customer)
    messages = []
    if conversation is not None:
        messages = [
            {
                "role": item.role,
                "content": item.content,
                "created_at": item.created_at.isoformat(),
            }
            for item in conversation.messages.all()
        ]
    return JsonResponse({
        "conversation_id": conversation.id if conversation else None,
        "messages": messages,
        "role": (
            "admin"
            if is_admin_request(request, customer)
            else "job_seeker"
        ),
    })


