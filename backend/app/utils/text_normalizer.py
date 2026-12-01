import re


def normalize_text(value: str) -> str:
    value = value.replace("_", " ").replace("-", " ")
    value = re.sub(r"[^a-zA-Z0-9\s]", " ", value.lower())
    return re.sub(r"\s+", " ", value).strip()


def singularize(token: str) -> str:
    if token.endswith("ies") and len(token) > 4:
        return token[:-3] + "y"
    if token.endswith("s") and not token.endswith("ss") and len(token) > 3:
        return token[:-1]
    return token


def normalized_tokens(value: str) -> set[str]:
    return {singularize(token) for token in normalize_text(value).split()}

