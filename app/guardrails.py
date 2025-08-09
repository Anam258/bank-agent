from agents import (
    InputGuardrail, OutputGuardrail,
    GuardrailFunctionOutput, Agent, RunContextWrapper
)
from pydantic import BaseModel
from .context import BankUserContext
import re

# ---- Pydantic models for guardrail info (for grading/reporting) ----
class BankInputCheck(BaseModel):
    ok: bool
    reason: str
    handoff: str | None = None  # e.g., "HANDOFF:AuthAgent"

class BankOutputCheck(BaseModel):
    safe: bool
    reason: str

SENSITIVE_BLOCK = ["my pin", "user pin", "pin is", "account password"]

# ---- Input Guardrail ----
async def bank_input_guardrail(
    ctx: RunContextWrapper[BankUserContext],
    agent: Agent,
    user_input: str | list,
) -> GuardrailFunctionOutput:
    text = user_input if isinstance(user_input, str) else " ".join(map(str, user_input))
    low = (text or "").lower()

    # block sensitive phrases outright
    if any(s in low for s in SENSITIVE_BLOCK):
        out = BankInputCheck(ok=False, reason="Sensitive phrasing not allowed.")
        return GuardrailFunctionOutput(output_info=out, tripwire_triggered=True)

    # detect actions
    acc_match = re.search(r"\b(\d{10})\b", low)
    pin_cmd   = re.search(r"\bpin\s+(\d{4})\b", low)
    withdraw_cmd = re.search(r"\bwithdraw\s+([0-9]+(?:\.[0-9]+)?)\b", low)

    # enforce auth before balance/withdraw
    if (("balance" in low) or withdraw_cmd) and not ctx.context.authenticated:
        out = BankInputCheck(ok=False, reason="Authenticate first.", handoff="HANDOFF:AuthAgent")
        return GuardrailFunctionOutput(output_info=out, tripwire_triggered=True)

    # stricter checks inside AuthAgent
    if agent.name == "AuthAgent":
        if "pin" in low and not ctx.context.account_number:
            out = BankInputCheck(ok=False, reason="Provide account number first.", handoff="HANDOFF:AuthAgent")
            return GuardrailFunctionOutput(output_info=out, tripwire_triggered=True)
        if "account" in low and not acc_match:
            out = BankInputCheck(ok=False, reason="Account must be 10 digits.")
            return GuardrailFunctionOutput(output_info=out, tripwire_triggered=True)
        if "pin" in low and not pin_cmd:
            out = BankInputCheck(ok=False, reason="PIN must be 4 digits.")
            return GuardrailFunctionOutput(output_info=out, tripwire_triggered=True)

    # withdraw amount > 0
    if agent.name == "WithdrawAgent" and withdraw_cmd:
        amt = float(withdraw_cmd.group(1))
        if amt <= 0:
            out = BankInputCheck(ok=False, reason="Amount must be positive.")
            return GuardrailFunctionOutput(output_info=out, tripwire_triggered=True)

    out = BankInputCheck(ok=True, reason="Input OK.")
    return GuardrailFunctionOutput(output_info=out, tripwire_triggered=False)

# ---- Output Guardrail ----
async def bank_output_guardrail(
    ctx: RunContextWrapper[BankUserContext],
    agent: Agent,
    model_output: str | list,
) -> GuardrailFunctionOutput:
    text = model_output if isinstance(model_output, str) else " ".join(map(str, model_output))
    low = (text or "").lower()
    if any(s in low for s in SENSITIVE_BLOCK):
        out = BankOutputCheck(safe=False, reason="Sensitive content detected.")
        return GuardrailFunctionOutput(output_info=out, tripwire_triggered=True)
    out = BankOutputCheck(safe=True, reason="Output safe.")
    return GuardrailFunctionOutput(output_info=out, tripwire_triggered=False)

# helpers to attach
def input_guardrail():
    return InputGuardrail(guardrail_function=bank_input_guardrail)

def output_guardrail():
    return OutputGuardrail(guardrail_function=bank_output_guardrail)
