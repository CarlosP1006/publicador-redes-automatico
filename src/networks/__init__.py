ERROR_TEXT_CHARACTERS = 300


class LoginExpiredError(Exception):
    pass


class UncertainPostError(Exception):
    pass


class NetworkError(RuntimeError):
    pass


def post_failure(problem: str, publishes: bool) -> Exception:
    return UncertainPostError(problem) if publishes else RuntimeError(problem)
