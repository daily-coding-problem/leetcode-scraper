"""Bug: `--timeframe 30d` asked LeetCode for a list name LeetCode does not have."""

from unittest.mock import MagicMock

import pytest
import requests

from database.database import Database
from leetcode.api.client import Client
from leetcode.api.configuration import Configuration
from leetcode.leetcode import LeetCode

# Both replies are what leetcode.com/graphql returned to a signed-out caller.
SIGNED_OUT_USER = {
    "data": {
        "userStatus": {
            "userId": None,
            "isSignedIn": False,
            "isMockUser": False,
            "isPremium": None,
            "isVerified": False,
            "username": "",
            "realName": None,
            "avatar": None,
            "isAdmin": False,
            "isSuperuser": False,
            "permissions": [],
            "isTranslator": False,
            "activeSessionId": 0,
            "checkedInToday": True,
            "completedFeatureGuides": [],
            "notificationStatus": None,
        }
    }
}
SIGNED_OUT_COMPANY_LIST = {"data": {"favoriteQuestionList": {"questions": []}}}


@pytest.fixture
def requested_lists(monkeypatch):
    """Stand in for LeetCode and collect the name of each list it is asked for."""
    names = []

    def post(url, json, headers):
        reply = MagicMock()
        if "favoriteSlug" in json.get("variables", {}):
            names.append(json["variables"]["favoriteSlug"])
            reply.json.return_value = SIGNED_OUT_COMPANY_LIST
        else:
            reply.json.return_value = SIGNED_OUT_USER
        return reply

    monkeypatch.setattr(requests, "post", post)
    return names


def test_30d_asks_leetcode_for_its_thirty_days_list(requested_lists):
    cursor = MagicMock()
    cursor.fetchone.return_value = [False]
    database = Database(connection=MagicMock(), cursor=cursor)
    leetcode = LeetCode(Client(Configuration()), database)

    with pytest.raises(Exception, match="No problems found for the company"):
        leetcode.fetch_and_store_company_problems("google", "30d")

    assert requested_lists == ["google-thirty-days"]
