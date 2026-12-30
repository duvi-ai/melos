from openai import RateLimitError

OUT_OF_MONEY = {
    "insufficient_quota",
    "credit_balance_exhausted",
    "organization_spend_limit_exceeded",
    "organization_usage_limit_exceeded",
    "project_spend_limit_exceeded",
    "api_key_spend_limit_exceeded",
}


def is_out_of_money(error: RateLimitError) -> bool:
    return bool({error.code, error.type} & OUT_OF_MONEY)
