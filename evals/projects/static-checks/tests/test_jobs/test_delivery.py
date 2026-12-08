from datetime import timedelta


async def test_records_delivery_time(bot, delivery_repository):
    bot.clock.advance(timedelta(minutes=1))
    started_at = bot.clock.now()

    await bot.deliver_once()

    finished_at = bot.clock.now()
    actual_delivery = await delivery_repository.get_one()
    assert started_at <= actual_delivery.sent_at <= finished_at
