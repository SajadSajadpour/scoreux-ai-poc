class AnalysisError(Exception):
    """An actionable local-input / processing error with a stable diagnostic code."""

    def __init__(self, code: str, message: str):
        self.code = code
        super().__init__(message)

    def diagnostic(self):
        return {"code": self.code, "message": str(self)}
