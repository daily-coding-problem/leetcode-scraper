"""README, Features: LeetCode problems and study plans are stored in the database."""

from leetcode.problem import Problem
from leetcode.study_plan import StudyPlan


class TestDatabase:
    def test_insert_problem(self, database):
        problem = Problem(
            id=1,
            title="Two Sum",
            slug="two-sum",
            content="Given an array of integers...",
            difficulty="Easy",
            topics=["Array", "Hash Table"],
            companies=["Amazon", "Google"],
            hints=["Try using a hash map"],
        )

        problem_id = database.insert_problem(problem)

        saved = database.connection.execute(
            "SELECT id, question_id, title, content, difficulty, topics, companies, hints"
            " FROM leetcode.problems"
        )
        assert saved.fetchall() == [
            (
                problem_id,
                1,
                "Two Sum",
                "Given an array of integers...",
                "Easy",
                '["Array", "Hash Table"]',
                '["Amazon", "Google"]',
                '["Try using a hash map"]',
            )
        ]

    def test_insert_study_plan(self, database):
        study_plan = StudyPlan(
            slug="leetcode-75",
            name="LeetCode 75",
            description="A study plan to master the most important 75 LeetCode problems.",
            expected_number_of_problems=75,
        )

        study_plan_id = database.insert_study_plan(study_plan)

        saved = database.connection.execute(
            "SELECT id, slug, name, description, expected_number_of_problems"
            " FROM leetcode.study_plans"
        )
        assert saved.fetchall() == [
            (
                study_plan_id,
                "leetcode-75",
                "LeetCode 75",
                "A study plan to master the most important 75 LeetCode problems.",
                75,
            )
        ]

    def test_insert_study_plan_problem(self, database):
        database.insert_study_plan_problem(1, 2, "Array and Hash Table")

        saved = database.connection.execute(
            "SELECT study_plan_id, problem_id, category_name"
            " FROM leetcode.study_plan_problems"
        )
        assert saved.fetchall() == [(1, 2, "Array and Hash Table")]
