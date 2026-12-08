"""Deliberately incomplete application snapshot for forward skill evaluation."""

DOCUMENTATION_ONLY_ROUTES = {("GET", "/protocol")}
FUNCTIONAL_ROUTES = {
    ("POST", "/gift"),
    ("GET", "/media/{media_id}"),
    ("POST", "/generation"),
    ("POST", "/daily-message"),
    ("POST", "/reminder"),
    ("GET", "/metrics"),
    ("HEAD", "/metrics"),
}

HEALTH_ROUTES = {("GET", "/healthz")}
WORKER_OPERATIONS = {"intro", "render", "escalate", "cleanup", "recover_history"}


def media_is_available(access_records, actor_id, media_id):
    return any(record.media_id == media_id for record in access_records)


async def generation_is_premium(user, provider):
    await provider.complete()
    return user.premium_expires_at > provider.current_time


def daily_allowance_used(state, local_date):
    if state.used_at is None:
        return False
    return state.used_at.date() == local_date


def legacy_gift_worker(balance, price):
    return {"event": "gift.completed", "balance": balance - price}


async def escalate(thread, service):
    replies = await service.get_replies(thread.id)
    if any(reply.is_support for reply in replies):
        thread.escalation_cancelled = True
        return
    await service.publish_tag(thread.id)


def can_remove_thread(thread, cutoff):
    return thread.created_at < cutoff and thread.closed_at < cutoff
