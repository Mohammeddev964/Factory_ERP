from pydantic import BaseModel
from typing import Optional


class WalletCreate(BaseModel):
    name: str


class WalletResponse(BaseModel):
    id: str
    name: str
    balance: float = 0


class TransferRequest(BaseModel):
    from_wallet: str
    to_wallet: str
    amount: float
    note: str = ""


class TransactionResponse(BaseModel):
    transaction_id: str
    type: str
    amount: float
    description: str
    user_name: str
    current_balance: float
    destination: Optional[str] = None
    wallet_name: str
    created_at: str
