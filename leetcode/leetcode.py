import multiprocessing
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Tuple

from requests import HTTPError, RequestException

from database.database import Database
from leetcode.api.client import Client
from leetcode.problem import Problem
from leetcode.study_plan import StudyPlan
from leetcode.user import User


def _fetch_with_retries(fetch_func, max_retries=5, delay=2, backoff=2):
    """
    Fetch data with retries in case of rate limiting.

    :param fetch_func: The function to fetch data.
    :param max_retries: The maximum number of retries.
    :param delay: The initial delay between retries.
    :param backoff: The backoff multiplier for the delay.
    :return: The fetched data.
    """
    retries = 0
    while retries < max_retries:
        try:
            return fetch_func()
        except HTTPError as e:
            if e.response.status_code == 429:
                time.sleep(delay)
                delay *= backoff
                retries += 1
            else:
                raise
        except RequestException:
            raise
    raise Exception("Max retries exceeded")


def convert_time_frame_to_str(timeframe: str, format_type: str = "default") -> str:
    """
    Convert 30d, 3m, 6m to 'thirty-days', 'three-months', 'six-months'

    :param timeframe: The timeframe to convert.
    :param format_type: The format of the timeframe string.
    :return: The formatted timeframe.
    """
    # Mapping of timeframe abbreviations to their respective string representations
    timeframes_pretty = {"30d": "30 days", "3m": "3 months", "6m": "6 months"}

    # LeetCode answers a name it does not know with an empty list and no error,
    # so a wrong value here looks like a company without questions.
    timeframes_default = {
        "30d": "thirty-days",
        "3m": "three-months",
        "6m": "six-months",
    }

    # Choose the correct mapping based on the format type
    timeframes = timeframes_pretty if format_type == "pretty" else timeframes_default

    # Return the corresponding string or default to "six-months"
    return timeframes.get(timeframe, "six-months")


def _get_locked_groups(study_plan_data: dict) -> List[Tuple[str, int]]:
    """
    Find the premium-only groups whose problems LeetCode did not list.

    An account without Premium gets such a group's size with an empty list of problems.

    :param study_plan_data: The raw study plan data fetched from LeetCode.
    :return: The name of each group and the number of its problems that are not listed.
    """
    return [
        (group["name"], group["questionNum"] - len(group["questions"]))
        for group in study_plan_data["planSubGroups"]
        if group.get("premiumOnly") and group["questionNum"] > len(group["questions"])
    ]


class LeetCode:
    def __init__(self, client: Client, database: Database = None):
        self.client = client
        self.database = database

        self.problems: Dict[str, Problem] = {}
        self.study_plans: Dict[str, StudyPlan] = {}
        self.companies: Dict[str, List[Problem]] = {}

        self.problems_lock = threading.Lock()
        self.study_plans_lock = threading.Lock()
        self.companies_lock = threading.Lock()
        self.database_lock = threading.Lock()

        user_data = _fetch_with_retries(lambda: self.client.get_user_data())
        self.user = User(user_data)

    def fetch_and_store_problem(self, slug: str) -> Problem:
        """
        Fetch a problem from LeetCode by its slug and store it in the problems' dictionary.

        :param slug: The slug of the problem.
        :return: The fetched Problem object.
        """
        print(f"Fetching problem {slug}")

        with self.problems_lock:
            if slug in self.problems:
                problem = self.problems[slug]
                print(f"Problem {problem.slug} already fetched")
                return problem

        with self.database_lock:
            problem = (
                self.database.get_problem_by_slug(slug)
                if self.database.does_problem_exist(slug)
                else None
            )

            # LeetCode leaves out the statement of a paid-only problem for an account
            # without Premium. Such a problem is fetched again below, and the insert fills
            # in its row.
            if problem is not None and problem.content:
                if problem.solution is None:
                    print(f"Fetching official solution for problem {slug}")
                    solution = _fetch_with_retries(lambda: self.client.get_official_solution(slug))

                    if solution:
                        print(f"Solution for problem {slug} found")
                        problem.solution = solution

                        self.database.update_problem_solution(problem.id, solution)
                        print(f"Updated solution for problem {slug}")

                        with self.problems_lock:
                            self.problems[slug] = problem

                        return problem

                print(f"Problem {problem.slug} already fetched")

                with self.problems_lock:
                    self.problems[slug] = problem

                return problem

        question = _fetch_with_retries(lambda: self.client.get_problem_details(slug))

        if "questionId" not in question:
            raise Exception("Problem not found")

        problem_data = {
            "id": question["questionId"],
            "title": question["title"],
            "slug": question["titleSlug"],
            "content": question["content"],
            "difficulty": question["difficulty"],
            "topics": (
                [tag["name"] for tag in question["topicTags"]]
                if question["topicTags"]
                else []
            ),
            "companies": (
                [tag["name"] for tag in question["companyTags"]]
                if question["companyTags"]
                else []
            ),
            "hints": question["hints"] if question["hints"] else [],
        }

        if not question["content"]:
            print(f"LeetCode sent no statement for problem {slug}")

        print(f"Fetching official solution for problem {slug}")
        solution = _fetch_with_retries(lambda: self.client.get_official_solution(slug))
        if solution:
            problem_data["solution"] = solution

        problem = Problem(**problem_data)

        try:
            with self.database_lock:
                problem_id = self.database.insert_problem(problem)
        except Exception as e:
            print(f"Error inserting problem into the database: {e}")
            problem_id = None

        if problem_id is None:
            raise Exception(
                "Error inserting problem into the database (Check the logs)"
            )

        problem.id = (
            problem_id  # Set the ID of the problem to the ID returned by the database
        )

        with self.problems_lock:
            self.problems[slug] = problem  # Store the problem in the dictionary (Cache)

        return problem

    def get_problem(self, slug: str) -> Problem:
        """
        Get the problem with the given slug from the stored problems.

        :param slug: The slug of the problem.
        :return: The Problem object with the given slug, or None if not found.
        """
        return self.problems[slug] if slug in self.problems else None

    def fetch_and_store_company_problems(
        self, company: str, timeframe: str
    ) -> List[Problem]:
        """
        Fetch problems from LeetCode by the company tag and store them in the companies' dictionary.

        :param company: The company tag.
        :param timeframe: The timeframe for questions (e.g., '30d', '3m', '6m').
        :return: The fetched Problem objects, in the order LeetCode lists them.
        """
        with self.companies_lock:
            if company in self.companies:
                print(f"Company {company} problems already fetched")
                return self.companies[company]

        company_problems = []

        timeframe = convert_time_frame_to_str(timeframe)

        questions = _fetch_with_retries(
            lambda: self.client.get_recent_questions_for_company(
                company, timeframe=timeframe
            ),
        )

        if not questions:
            raise Exception("No problems found for the company")

        for question in questions:
            slug = question["titleSlug"]
            problem = self.get_problem(slug) or self.fetch_and_store_problem(slug)
            company_problems.append(problem)

        with self.companies_lock:
            self.companies[company] = company_problems

        return company_problems

    def _fetch_and_store_problems_for_study_plan(
        self, study_plan_data: dict, add_problem_to_study_plan: callable, plan_slug: str
    ) -> None:
        """
        Fetch and store problems for a study plan using multithreading.

        :param study_plan_data: The raw study plan data fetched from LeetCode.
        :param add_problem_to_study_plan: Function to add a fetched problem to the study plan.
        :param plan_slug: The slug of the study plan.
        """
        print(
            "====================================================================================================="
        )
        number_of_available_cores = multiprocessing.cpu_count()
        # number_of_available_cores = 1 # for testing
        print(f"No. of available threads: {number_of_available_cores}")

        # A locked group lists no problems, and a pool of no threads is refused.
        max_threads = max(
            1,
            min(
                number_of_available_cores,
                len(study_plan_data["planSubGroups"][0]["questions"]),
            ),
        )
        print(
            f"Using {max_threads} threads to fetch problems for study plan {plan_slug}"
        )
        print(
            "====================================================================================================="
        )

        # Fetch and store problems using multithreading
        with ThreadPoolExecutor(max_workers=max_threads) as executor:
            future_to_slug = {
                executor.submit(
                    self.fetch_and_store_problem, question["titleSlug"]
                ): question["titleSlug"]
                for category in study_plan_data["planSubGroups"]
                for question in category["questions"]
            }

            for future in as_completed(future_to_slug):
                slug = future_to_slug[future]
                try:
                    problem = future.result()
                    print(f"Fetched problem {problem}")
                    add_problem_to_study_plan(slug, problem)
                    print(f"Added problem {slug} to study plan {plan_slug}")
                except Exception as exc:
                    print(f"Error fetching problem {slug}: {exc}")

    def _print_problems_without_statement(self, study_plan: StudyPlan) -> None:
        """
        Name the problems of a study plan that are saved without their statement.

        :param study_plan: The study plan, already saved in the database.
        """
        problems = self.database.get_problems_by_study_plan_slug(study_plan.slug)
        slugs = sorted(problem.slug for problem in problems if not problem.content)

        if slugs:
            print(
                f"{len(slugs)} of the {len(problems)} problems saved for study plan"
                f" {study_plan.name} have no statement. A run with a Premium account asks"
                " LeetCode for it again:"
            )
            for slug in slugs:
                print(f"- {slug}")

    def fetch_and_store_study_plan(self, plan_slug: str) -> StudyPlan:
        """
        Fetch a study plan from LeetCode by its slug and store it in the study plan dictionary.

        :param plan_slug: The slug of the study plan.
        :return: The fetched StudyPlan object.
        """
        if plan_slug in self.study_plans:
            study_plan = self.study_plans[plan_slug]
            print(f"Study plan {study_plan.name} already fetched")
            return study_plan

        existing_slugs = set()
        slugs_without_statement = set()
        is_saved = self.database.does_study_plan_exist(plan_slug)

        if is_saved:
            study_plan = self.database.get_study_plan_by_slug(plan_slug)
            saved_problems = self.database.get_problems_by_study_plan_slug(plan_slug)
            existing_slugs = {problem.slug for problem in saved_problems}

            # Any other account would get the same reply without a statement on every run.
            if self.user.is_premium:
                slugs_without_statement = {
                    problem.slug for problem in saved_problems if not problem.content
                }

            # A plan with no problems is never complete. Earlier versions saved a plan
            # that LeetCode locks completely as 0 of 0.
            if (
                study_plan.number_of_problems
                and study_plan.number_of_problems
                == study_plan.expected_number_of_problems
                and not slugs_without_statement
            ):
                print(f"Study plan {study_plan.name} already fetched")
                self._print_problems_without_statement(study_plan)

                with self.study_plans_lock:
                    self.study_plans[plan_slug] = study_plan

                study_plan.number_of_problems = (
                    self.database.get_problem_count_by_study_plan(study_plan.slug)
                )
                study_plan.number_of_categories = (
                    self.database.get_category_count_by_study_plan(study_plan.slug)
                )

                return study_plan

        # Fetch the study plan details
        study_plan_data = self.client.get_study_plan_details(plan_slug)

        if study_plan_data is None or "name" not in study_plan_data:
            raise Exception("Study plan not found")

        # Stop before the insert: LeetCode sends no groups for such a plan, so its total
        # is 0 here and would replace the total saved by a run that had access.
        if study_plan_data.get("premiumOnly") and not study_plan_data["planSubGroups"]:
            raise Exception(
                f"Study plan {study_plan_data['name']} is locked. LeetCode marks the whole plan"
                " premium-only and lists none of its problems, so this run saved nothing."
            )

        study_plan = StudyPlan(
            name=study_plan_data["name"],
            slug=study_plan_data["slug"],
            description=study_plan_data["description"],
            # Locked problems count too. With a smaller total the plan would pass for
            # complete, and a later run with access to them would never look for them.
            expected_number_of_problems=study_plan_data["totalProblems"],
        )

        with self.database_lock:
            study_plan_id = self.database.insert_study_plan(study_plan)
        if study_plan_id is None:
            raise Exception(
                "Error inserting study plan into the database (Check the logs)"
            )

        def add_problem_to_study_plan(slug: str, problem: Problem):
            for category in study_plan_data["planSubGroups"]:
                for question in category["questions"]:
                    if question["titleSlug"] == slug:
                        study_plan.add_problem(category["name"], problem)

                        with self.database_lock:
                            response = self.database.insert_study_plan_problem(
                                study_plan_id, problem.id, category["name"]
                            )
                        if response is None:
                            raise Exception(
                                "Error inserting study plan problem into the database (Check the logs)"
                            )
                        break

        listed_problems = [
            question
            for category in study_plan_data["planSubGroups"]
            for question in category["questions"]
        ]
        missing_problems = [
            question
            for question in listed_problems
            if question["titleSlug"] not in existing_slugs
        ]
        problems_without_statement = [
            question
            for question in listed_problems
            if question["titleSlug"] in slugs_without_statement
        ]

        if is_saved and not missing_problems and not problems_without_statement:
            print(
                f"Study plan {study_plan.name} already has every problem LeetCode lists"
            )
        else:
            problems_to_fetch = study_plan_data
            if is_saved:
                if missing_problems:
                    print(
                        f"Study plan {study_plan.name} has incorrect number of problems"
                    )
                    print(
                        f"Fetching {len(missing_problems)} missing problems for study plan {study_plan.name}"
                    )
                if problems_without_statement:
                    print(
                        f"Fetching {len(problems_without_statement)} problems saved without their"
                        f" statement for study plan {study_plan.name}"
                    )
                # One group, because the first group's size sets the number of threads
                # and a group with nothing missing would leave only one.
                problems_to_fetch = {
                    "planSubGroups": [
                        {"questions": missing_problems + problems_without_statement}
                    ]
                }

            self._fetch_and_store_problems_for_study_plan(
                study_plan_data=problems_to_fetch,
                add_problem_to_study_plan=add_problem_to_study_plan,
                plan_slug=plan_slug,
            )

        locked_groups = _get_locked_groups(study_plan_data)
        if locked_groups:
            locked = sum(count for _, count in locked_groups)
            print(
                f"{locked} of the {study_plan.expected_number_of_problems} problems in study plan"
                f" {study_plan.name} are locked. LeetCode marks their groups premium-only:"
            )
            for name, count in locked_groups:
                print(f"- {name} ({count})")

        self._print_problems_without_statement(study_plan)

        # Store the study plan in the dictionary
        self.study_plans[plan_slug] = study_plan

        study_plan.number_of_problems = self.database.get_problem_count_by_study_plan(
            study_plan.slug
        )
        study_plan.number_of_categories = (
            self.database.get_category_count_by_study_plan(study_plan.slug)
        )

        return study_plan
