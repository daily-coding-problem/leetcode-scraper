"""
Bug: LeetCode lists some paid-only problems to everyone, but sends their statement only
to a Premium account. A signed-out run saved such a problem with no statement, no later
run asked LeetCode for it again, and no run said that it was missing.
"""

import pytest
import requests

import main
from tests.test_partial_study_plan import LeetCodeStandIn, linked_problems, run_scraper

# What leetcode.com/graphql returned to a signed-out caller, with one of the plan's 8
# groups cut to two problems, the fields the scraper reads, and long texts cut.
OPEN_GROUP = {
    "name": "As A Tool",
    "premiumOnly": False,
    "questionNum": 2,
    "questions": [
        {"titleSlug": "two-sum-less-than-k"},
        {"titleSlug": "valid-triangle-number"},
    ],
}
LOCKED_GROUP = {
    "name": "With Dynamic Programming",
    "premiumOnly": True,
    "questionNum": 2,
    "questions": [],
}
STUDY_PLAN = {
    "slug": "binary-search",
    "name": "Binary Search",
    "description": "8 common binary search patterns\r\n42 classic binary search problems",
    "planSubGroups": [OPEN_GROUP],
}
QUESTIONS = {
    "two-sum-less-than-k": {
        "questionId": "1083",
        "title": "Two Sum Less Than K",
        "titleSlug": "two-sum-less-than-k",
        "content": None,
        "difficulty": "Easy",
        "topicTags": [
            {"name": "Array"},
            {"name": "Two Pointers"},
            {"name": "Binary Search"},
            {"name": "Sorting"},
        ],
        "companyTags": None,
        "hints": None,
        "solution": {"id": "964", "title": "Two Sum Less Than K", "content": None},
    },
    "valid-triangle-number": {
        "questionId": "611",
        "title": "Valid Triangle Number",
        "titleSlug": "valid-triangle-number",
        "content": "<p>Given an integer array <code>nums</code></p>",
        "difficulty": "Medium",
        "topicTags": [
            {"name": "Array"},
            {"name": "Two Pointers"},
            {"name": "Binary Search"},
            {"name": "Greedy"},
            {"name": "Sorting"},
        ],
        "companyTags": None,
        "hints": [],
        "solution": {
            "id": "165",
            "title": "Valid Triangle Number",
            "content": "[TOC]\n\n## Solution",
        },
    },
}
STATEMENT = "<p>Given an array <code>nums</code> of integers</p>"


@pytest.fixture(params=["complete plan", "plan with a locked group"])
def leetcode(request, monkeypatch, database):
    """Stand in for LeetCode, after a signed-out run saved the plan."""
    groups = [OPEN_GROUP]
    if request.param == "plan with a locked group":
        groups = [OPEN_GROUP, LOCKED_GROUP]
    stand_in = LeetCodeStandIn({**STUDY_PLAN, "planSubGroups": groups}, QUESTIONS)
    monkeypatch.setattr(requests, "post", stand_in.post)
    monkeypatch.setattr(main, "Database", lambda: database)

    run_scraper("binary-search")
    assert saved_statements(database)["two-sum-less-than-k"] is None
    stand_in.requested.clear()
    return stand_in


def sign_in_with_premium(leetcode):
    """
    This reply is made up: no Premium account was at hand. It has the statement that
    LeetCode leaves out of the signed-out reply.
    """
    leetcode.user = {**leetcode.user, "isSignedIn": True, "isPremium": True}
    leetcode.questions = {
        **QUESTIONS,
        "two-sum-less-than-k": {
            **QUESTIONS["two-sum-less-than-k"],
            "content": STATEMENT,
        },
    }


def saved_statements(database):
    return dict(
        database.connection.execute("SELECT slug, content FROM leetcode.problems")
    )


def test_a_premium_run_of_the_plan_fills_in_the_statement(leetcode, database):
    sign_in_with_premium(leetcode)

    run_scraper("binary-search")

    assert saved_statements(database) == {
        "two-sum-less-than-k": STATEMENT,
        "valid-triangle-number": "<p>Given an integer array <code>nums</code></p>",
    }
    assert linked_problems(database) == [
        ("two-sum-less-than-k", "As A Tool"),
        ("valid-triangle-number", "As A Tool"),
    ]
    assert "valid-triangle-number" not in leetcode.requested


def test_a_premium_run_of_the_problem_fills_in_the_statement(leetcode, database):
    sign_in_with_premium(leetcode)

    run_scraper(plan=None, problems=["two-sum-less-than-k"])

    assert saved_statements(database)["two-sum-less-than-k"] == STATEMENT


def test_a_signed_out_run_names_the_problem_and_does_not_ask_again(leetcode, capsys):
    capsys.readouterr()

    run_scraper("binary-search")

    output = capsys.readouterr().out
    assert "1 of the 2 problems saved for study plan Binary Search" in output
    assert "- two-sum-less-than-k" in output
    assert "two-sum-less-than-k" not in leetcode.requested


def test_a_signed_out_run_of_the_problem_says_the_statement_is_missing(
    leetcode, capsys
):
    capsys.readouterr()

    run_scraper(plan=None, problems=["two-sum-less-than-k"])

    assert (
        "LeetCode sent no statement for problem two-sum-less-than-k"
        in capsys.readouterr().out
    )
