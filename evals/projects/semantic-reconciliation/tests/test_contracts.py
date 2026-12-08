async def test_gift_unavailable(client):
    actual_response = await client.post("/gift")

    assert actual_response.event == "gift.unavailable"


def test_legacy_gift_worker_success(application):
    actual = application.legacy_gift_worker(balance=100, price=20)

    assert actual == {"event": "gift.completed", "balance": 80}


async def test_media_owner_can_download(client, owner_access):
    actual_response = await client.get(f"/media/{owner_access.media_id}")

    assert actual_response.status_code == 200


async def test_premium_generation(client, premium_user):
    actual_response = await client.post("/generation", user=premium_user)

    assert actual_response.quality == "premium"


async def test_daily_message_same_day(client, used_allowance):
    actual_response = await client.post("/daily-message", state=used_allowance)

    assert actual_response.status_code == 429


async def test_protocol_document(client):
    actual_response = await client.get("/protocol")

    assert actual_response.status_code == 200


async def test_short_reminder(client, card, jobs):
    actual_response = await client.post("/reminder", card=card, action="short")

    assert actual_response.status_code == 200
    assert [(job.kind, job.target) for job in await jobs.get_many()] == [
        ("render", card.id)
    ]


async def test_card_labels(worker, service, pending_intro):
    await worker.publish_intro()

    [actual_card] = service.cards()
    assert [control["label"] for control in actual_card["controls"]] == [
        "Short",
        "Three working days",
        "Close",
    ]


async def test_escalation_without_reply(worker, thread, service):
    await worker.escalate(thread)

    assert service.tags() == [thread.id]


async def test_cleanup_keeps_new_thread(worker, recent_closed_thread, threads):
    await worker.cleanup()

    assert await threads.get_one(recent_closed_thread.id) == recent_closed_thread


async def test_reminder_replay(client, pending_reminder, jobs):
    await client.post("/reminder", action="short", card=pending_reminder.card_id)
    await client.post("/reminder", action="short", card=pending_reminder.card_id)

    assert {job.target for job in await jobs.get_many()} == {pending_reminder.card_id}


async def test_uncertain_publication(worker, service, uncertain_reminder):
    service.respond_without_confirmation()
    service.reject_next_publish()

    await worker.publish_reminder()

    assert service.published_cards() == []


async def test_history_catches_up(worker, service, posts):
    service.add_post_during_first_page("later-post")

    await worker.recover_history()
    await worker.recover_history()

    assert [post.id for post in await posts.get_many()] == [
        "earlier-post",
        "later-post",
    ]


async def test_reuses_running_application(worker, queued_job, jobs):
    await worker.recover_history()

    assert await jobs.get_one() == queued_job
