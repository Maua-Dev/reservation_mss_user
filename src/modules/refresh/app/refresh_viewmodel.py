class RefreshViewmodel:
    access_token: str
    message: str

    def __init__(self, access_token: str):
        self.access_token = access_token
        self.message = "Tokens refreshed successfully"

    def to_dict(self):
        return {
            "access_token": self.access_token,
            "message": self.message,
        }