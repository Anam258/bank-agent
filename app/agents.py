from agents import Agent
from .config import model
from .tools import set_account_tool, verify_pin_tool, check_balance, withdraw
from .guardrails import input_guardrail, output_guardrail
from .instructions import AUTH_INSTR, TRIAGE_INSTR, BAL_INSTR, WD_INSTR

auth_agent = Agent(
    name="AuthAgent",
    instructions=AUTH_INSTR,
    tools=[set_account_tool, verify_pin_tool],
    model=model,
    input_guardrails=[input_guardrail()],
    output_guardrails=[output_guardrail()],
)

triage_agent = Agent(
    name="TriageAgent",
    instructions=TRIAGE_INSTR,
    model=model,
    input_guardrails=[input_guardrail()],
    output_guardrails=[output_guardrail()],
)

balance_agent = Agent(
    name="BalanceAgent",
    instructions=BAL_INSTR,
    tools=[check_balance],
    model=model,
    input_guardrails=[input_guardrail()],
    output_guardrails=[output_guardrail()],
)

withdraw_agent = Agent(
    name="WithdrawAgent",
    instructions=WD_INSTR,
    tools=[withdraw],
    model=model,
    input_guardrails=[input_guardrail()],
    output_guardrails=[output_guardrail()],
)
