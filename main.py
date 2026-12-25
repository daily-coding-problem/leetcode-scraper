import os
import argparse
from dotenv import load_dotenv

from database.database import Database
from leetcode.api.client import Client
from leetcode.api.configuration import Configuration
from leetcode.leetcode import LeetCode, convert_time_frame_to_str
from utilities import print_random_banner
from utilities.poetry import get_name, get_description, get_authors, get_version

# Load environment variables
load_dotenv()


def main(args):
    csrf_token = args.csrf_token
    leetcode_session = args.leetcode_session
    problems = args.problems
    plans = args.plans
    company = args.company
    timeframe = args.timeframe

    if not leetcode_session and not csrf_token:
        print(
            "Using Non-Premium LeetCode account. Some premium only data will not be returned."
        )
        print(
            "====================================================================================================="
        )

    configuration = Configuration()
    configuration.auth["csrf_token"] = csrf_token
    configuration.auth["leetcode_session"] = leetcode_session

    client = Client(configuration)
    leetcode = LeetCode(client, database=Database())

    if problems:
        for index, problem in enumerate(problems):
            print(f"Fetching problem details: {problem}")
            try:
                problem_details = leetcode.fetch_and_store_problem(problem)
                print(
                    "====================================================================================================="
                )
                print(problem_details)
            except Exception as e:
                print(e)

            if (index + 1) < len(problems):
                print(
                    "====================================================================================================="
                )

    if plans:
        for index, plan in enumerate(plans):
            print(f"Fetching study plan problems: {plan}")
            try:
                study_plan = leetcode.fetch_and_store_study_plan(plan)
                print(
                    "====================================================================================================="
                )
                print(study_plan)
            except Exception as e:
                print(e)

            if (index + 1) < len(plans):
                print(
                    "====================================================================================================="
                )

    if company:
        timeframe_str = convert_time_frame_to_str(timeframe, format_type="pretty")

        print(
            f"Fetching company related problems: {company} for the last {timeframe_str}"
        )

        try:
            company_problems = leetcode.fetch_and_store_company_problems(
                company, timeframe
            )
            print(
                "====================================================================================================="
            )
            print(company_problems)
        except Exception as e:
            print(e)


if __name__ == "__main__":
    project_name = get_name().replace("-", " ")
    print_random_banner(project_name)
    print(f"{get_name()} v{get_version()}")
    print(f"{get_description()}")
    print(f"Author(s): {get_authors()}")
    print(
        "====================================================================================================="
    )

    parser = argparse.ArgumentParser(
        description="Fetch and store LeetCode study plan details."
    )
    parser.add_argument(
        "--csrf_token",
        type=str,
        default=os.getenv("CSRF_TOKEN"),
        help="CSRF token for authentication",
    )
    parser.add_argument(
        "--leetcode_session",
        type=str,
        default=os.getenv("LEETCODE_SESSION"),
        help="LeetCode session cookie",
    )
    parser.add_argument(
        "--problems",
        type=str,
        nargs="+",
        default=None,
        help="Slugs of the problems to fetch",
    )
    parser.add_argument(
        "--plans",
        type=str,
        nargs="+",
        default=None,
        help="Slugs of the study plans to fetch",
    )
    parser.add_argument(
        "--company",
        type=str,
        default=None,
        help="Company name to filter problems by",
    )
    parser.add_argument(
        "--timeframe",
        type=str,
        default="6m",
        help="The timeframe for questions: '30d' (thirty-days), '3m' (three-months) or '6m' (six-months)",
    )

    args = parser.parse_args()

    main(args)
