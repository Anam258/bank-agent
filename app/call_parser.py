import re
from agents import RunContextWrapper
from .context import BankUserContext
from .tools import set_account_tool, verify_pin_tool, check_balance, withdraw

CALL_PATTERNS = {
    "set_account_tool": re.compile(r"^CALL:set_account_tool\s+account_number=(\d{10})\s*$", re.I),
    "verify_pin_tool":  re.compile(r"^CALL:verify_pin_tool\s+pin=(\d{4})\s*$", re.I),
    "check_balance":    re.compile(r"^CALL:check_balance\s*$", re.I),
    "withdraw":         re.compile(r"^CALL:withdraw\s+amount=([0-9]+(?:\.[0-9]+)?)\s*$", re.I),
}

def handle_call_line(line: str, ctx: BankUserContext) -> str | None:
    m = CALL_PATTERNS["set_account_tool"].match(line)
    if m:
        return set_account_tool(RunContextWrapper(ctx), m.group(1))

    m = CALL_PATTERNS["verify_pin_tool"].match(line)
    if m:
        return verify_pin_tool(RunContextWrapper(ctx), m.group(1))

    m = CALL_PATTERNS["check_balance"].match(line)
    if m:
        return check_balance(RunContextWrapper(ctx))

    m = CALL_PATTERNS["withdraw"].match(line)
    if m:
        return withdraw(RunContextWrapper(ctx), float(m.group(1)))

    return None

def process_llm_output(text: str, ctx: BankUserContext) -> str:
    line = (text or "").strip()
    tool_result = handle_call_line(line, ctx)
    return tool_result if tool_result is not None else text
