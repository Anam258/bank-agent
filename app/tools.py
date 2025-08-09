from agents import function_tool, RunContextWrapper
from .context import BankUserContext
from .db import accounts_db
from .validators import valid_account, valid_pin

# ----------------- PURE PY HELPERS (directly callable) -----------------

def _set_account(wrapper: RunContextWrapper[BankUserContext], account_number: str) -> str:
    if not valid_account(account_number):
        return "❌ Invalid account number format. Please provide a 10-digit numeric account number."
    if account_number not in accounts_db:
        return "❌ Account not found. Please recheck your account number."
    wrapper.context.account_number = account_number
    return "✅ Account number saved."

def _verify_pin(wrapper: RunContextWrapper[BankUserContext], pin: str) -> str:
    if not valid_pin(pin):
        return "❌ Invalid PIN format. Enter 4 digits."
    acc = wrapper.context.account_number
    if not acc:
        return "⚠️ No account set yet. Provide your account number first."
    if accounts_db[acc]["pin"] == pin:
        wrapper.context.authenticated = True
        return "🔐 Authentication successful."
    return "❌ Incorrect PIN. Try again."

def _check_balance(wrapper: RunContextWrapper[BankUserContext]) -> str:
    if not wrapper.context.authenticated:
        return "HANDOFF:AuthAgent"
    acc = wrapper.context.account_number
    if not acc or acc not in accounts_db:
        return "❌ Account not found."
    bal = accounts_db[acc]["balance"]
    return f"💰 Your balance is ${bal:.2f}."

def _withdraw(wrapper: RunContextWrapper[BankUserContext], amount: float) -> str:
    if not wrapper.context.authenticated:
        return "HANDOFF:AuthAgent"
    if amount is None or amount <= 0:
        return "❌ Invalid amount. Please enter a positive number."
    acc = wrapper.context.account_number
    if not acc or acc not in accounts_db:
        return "❌ Account not found."
    if accounts_db[acc]["balance"] >= amount:
        accounts_db[acc]["balance"] -= amount
        return f"✅ Withdrawal successful. New balance: ${accounts_db[acc]['balance']:.2f}."
    return "❌ Insufficient balance."

# ------------- CONVENIENCE CALLS (ctx -> RunContextWrapper) -------------

def set_account(ctx: BankUserContext, account_number: str) -> str:
    return _set_account(RunContextWrapper(ctx), account_number)

def verify_pin(ctx: BankUserContext, pin: str) -> str:
    return _verify_pin(RunContextWrapper(ctx), pin)

def check_balance_direct(ctx: BankUserContext) -> str:
    return _check_balance(RunContextWrapper(ctx))

def withdraw_direct(ctx: BankUserContext, amount: float) -> str:
    return _withdraw(RunContextWrapper(ctx), amount)

# ------------------- SDK FunctionTool wrappers -------------------------

@function_tool
def set_account_tool(wrapper: RunContextWrapper[BankUserContext], account_number: str) -> str:
    return _set_account(wrapper, account_number)

@function_tool
def verify_pin_tool(wrapper: RunContextWrapper[BankUserContext], pin: str) -> str:
    return _verify_pin(wrapper, pin)

@function_tool
def check_balance(wrapper: RunContextWrapper[BankUserContext]) -> str:
    return _check_balance(wrapper)

@function_tool
def withdraw(wrapper: RunContextWrapper[BankUserContext], amount: float) -> str:
    return _withdraw(wrapper, amount)
