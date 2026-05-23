from scrapper_agent.config import Settings

from scrapper_agent.llm.client import LLMClient, load_prompt

from scrapper_agent.models.goal import ParsedGoal, SearchPlan





def parse_goal(goal: str, settings: Settings) -> ParsedGoal:

    client = LLMClient(settings)

    system = load_prompt("goal_parse.txt")

    user = f"Research goal:\n{goal}"

    parsed = client.complete_json(system, user, ParsedGoal)

    parsed.raw_goal = goal

    return parsed





def create_search_plan(goal: ParsedGoal, settings: Settings) -> SearchPlan:

    client = LLMClient(settings)

    system = load_prompt("search_plan.txt")

    user = f"Parsed goal:\n{goal.model_dump_json(indent=2)}"

    return client.complete_json(system, user, SearchPlan)


