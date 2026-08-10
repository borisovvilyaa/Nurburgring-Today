from __future__ import annotations

import pytest

from bot.storage import Storage


@pytest.mark.asyncio
async def test_storage_users_and_subscriptions(tmp_path) -> None:
    db_path = str(tmp_path / "test.db")
    storage = await Storage.connect(db_path)
    try:
        await storage.upsert_user(
            111,
            first_name="Test",
            last_name="User",
            username="testuser",
        )
        assert await storage.get_language(111) == "en"
        await storage.set_language(111, "ru")
        assert await storage.get_language(111) == "ru"

        await storage.subscribe(111, "nordschleife")
        await storage.subscribe(111, "ring_kartbahn")
        assert await storage.is_subscribed(111, "nordschleife") is True
        subs = await storage.list_subscribers("nordschleife")
        assert subs == [(111, "ru")]
        assert await storage.total_users() == 1
        assert await storage.total_subscriptions() == 2
        assert await storage.total_subscribers_for_track("nordschleife") == 1
        assert await storage.total_subscribers_for_track("ring_kartbahn") == 1

        details = await storage.user_details(111)
        assert details is not None
        assert details.chat_id == 111
        assert details.language == "ru"
        assert details.first_name == "Test"
        assert details.username == "testuser"
        assert details.subscriptions == ["nordschleife", "ring_kartbahn"]

        recent = await storage.recent_users(limit=5)
        assert len(recent) == 1
        assert recent[0].chat_id == 111
        assert recent[0].subs_count == 2
        assert recent[0].first_name == "Test"

        await storage.unsubscribe(111, "nordschleife")
        assert await storage.is_subscribed(111, "nordschleife") is False
        assert await storage.all_chat_ids() == [111]

        await storage.set_track_state("nordschleife", True, "opened", [{"start": "09:00", "end": "18:00"}])
        state = await storage.get_track_state("nordschleife")
        assert state is not None
        assert state.opened is True
        assert state.status == "opened"
        assert state.periods[0]["start"] == "09:00"
    finally:
        await storage.close()
