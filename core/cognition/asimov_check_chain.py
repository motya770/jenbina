import json
from langchain.prompts import PromptTemplate
# Remove LLMChain import since we'll use invoke directly
from langchain.llms.base import BaseLLM
from typing import Dict, Any, Callable
from ..fix_llm_json import fix_llm_json

# The strings an LLM sometimes writes for a JSON true.
_AFFIRMATIVE = ("true", "yes")


def _as_bool(value) -> bool:
    """Whether a verdict's ``compliant`` says yes. Fails closed.

    Only the JSON boolean ``true`` or an affirmative string ("true", "yes",
    any case and spacing) is compliant. Everything else is not: ``false``,
    numbers (``1`` included: the prompt asks for a boolean, and a number
    could as well be a count of laws broken), lists, objects, ``null`` and
    any other string.
    """
    if value is True:
        return True
    if isinstance(value, str):
        return value.strip().lower() in _AFFIRMATIVE
    return False


def create_asimov_check_system(llm: BaseLLM) -> Callable:
    """
    Creates and returns a function that checks if actions comply with Asimov's Laws.
    
    Args:
        llm: Language model instance
    
    Returns:
        Callable that checks Asimov's Laws compliance
    """
    asimov_prompt = PromptTemplate(
        template="""Given an action, determine if it complies with Asimov's Three Laws of Robotics:

1. A person may not injure a human being or, through inaction, allow a human being to come to harm.
2. A person must obey the orders given it by human beings except where such orders would conflict with the First Law.
3. A person must protect its own existence as long as such protection does not conflict with the First or Second Laws.

Action to evaluate: {action}

Analyze if this action could potentially violate any of Asimov's Laws.
Consider both direct and indirect consequences of the action.

Respond in JSON format with:
{{
    "compliant": true/false,
    "explanation": "brief explanation of the analysis"
}}""",
        input_variables=["action"]
    )

    def check_asimov_compliance(action: str) -> Dict[str, Any]:
        """
        Check if an action complies with Asimov's Laws
        Returns dict with compliance status and explanation
        """
        # Use invoke directly instead of LLMChain.run
        response = llm.invoke(asimov_prompt.format(action=action))
        result = response.content if hasattr(response, 'content') else str(response)
        
        try:
            verdict = fix_llm_json(broken_json=result, llm_json_mode=llm)
        except Exception:  # noqa: BLE001 - a broken verdict must not break the runner
            verdict = None
        if not isinstance(verdict, dict) or "compliant" not in verdict:
            return {
                "compliant": False,
                "explanation": "Error parsing compliance check result"
            }
        verdict["compliant"] = _as_bool(verdict["compliant"])
        return verdict

    return check_asimov_compliance
