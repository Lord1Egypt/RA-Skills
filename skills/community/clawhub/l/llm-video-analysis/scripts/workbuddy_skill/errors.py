class SkillError(Exception):
    """A deliberately safe, user-facing failure; never include raw provider exceptions."""

    def __init__(
        self, code: str, message: str = "", exit_code: int = 1, *, action_url: str | None = None
    ) -> None:
        self.code = code
        self.message = message or code
        self.exit_code = exit_code
        self.action_url = action_url
        super().__init__(self.message)
