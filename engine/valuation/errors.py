"""Errors raised by the valuation engine."""


class ValuationInputError(Exception):
    """An input is missing or inconsistent. No value is returned.

    `input_name` names the input the valuer must fix, for example
    "free cash flow, year 3". `message` is the plain-language explanation.
    """

    def __init__(self, input_name: str, message: str) -> None:
        self.input_name = input_name
        self.message = message
        super().__init__(f"{input_name}: {message}")
