from pydantic import BaseModel

class BankUserContext(BaseModel):
    account_number: str | None = None
    authenticated: bool = False
    current_action: str | None = None
