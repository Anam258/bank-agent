# app/runner.py

import re
from agents import Runner
from agents import InputGuardrailTripwireTriggered, OutputGuardrailTripwireTriggered

from .context import BankUserContext
from .agents import auth_agent, triage_agent, balance_agent, withdraw_agent
from .guardrails import BankInputCheck, BankOutputCheck
from .call_parser import process_llm_output
# ✅ use direct helpers (pure Python), NOT FunctionTool wrappers
from .tools import set_account, verify_pin, check_balance_direct, withdraw_direct


def _extract_guardrail_info(exc):
    # Works across SDK variants
    guardrail = getattr(exc, "guardrail_output", None)
    if guardrail is None and exc.args:
        guardrail = exc.args[0]
    info = getattr(guardrail, "output_info", None)
    return info


def run_cli():
    ctx = BankUserContext()
    current = auth_agent
    print("Welcome to Bank Agent 👋\n• Start: type your 10-digit account number:\n• Then: type your 4-digit PIN\n• Commands: balance, withdraw 200\n• Type 'exit' to quit.")


    while True:
        user_input = input("\n🧑 You: ").strip()
        if user_input.lower() == "exit":
            print("👋 Bye!")
            break

        # Always force auth first
        if not ctx.authenticated and current is not auth_agent:
            current = auth_agent

        # ---------- Controller FAST-PATH ----------
        low = user_input.lower()

        # 10-digit account anywhere in input
        m_acc = re.search(r"\b(\d{10})\b", low)
        # 'pin 1234'
        m_pin = re.search(r"\bpin\s+(\d{4})\b", low)
        # 'withdraw 200'
        m_wd = re.search(r"\bwithdraw\s+([0-9]+(?:\.[0-9]+)?)\b", low)
        # also accept bare 4-digit input as PIN
        bare_pin = re.fullmatch(r"\d{4}", low)


        # Set account number if not set yet
        if m_acc and not ctx.account_number:
            out = set_account(ctx, m_acc.group(1))  # direct helper
            print("\n🧠 Final:", out)
            current = auth_agent  # stay on auth to ask PIN next
            continue

        # Verify PIN when account is present but not authed
        if (m_pin or bare_pin) and ctx.account_number and not ctx.authenticated:
            pin_val = (m_pin.group(1) if m_pin else bare_pin.group(0))
            out = verify_pin(ctx, pin_val)   # direct helper
            print("\n🧠 Final:", out)
            if "successful" in out.lower():
                current = triage_agent
            else:
                current = auth_agent
            continue

        # Balance after auth
        if "balance" in low and ctx.authenticated:
            out = check_balance_direct(ctx)         # direct helper
            print("\n🧠 Final:", out)
            current = triage_agent
            continue

        # Withdraw after auth
        if m_wd and ctx.authenticated:
            amt = float(m_wd.group(1))
            out = withdraw_direct(ctx, amt)         # direct helper
            print("\n🧠 Final:", out)
            current = triage_agent
            continue

        # If asked balance/withdraw before auth, nudge to auth
        if (("balance" in low) or m_wd) and not ctx.authenticated:
            print("\n🧠 Final: Authenticate first. → HANDOFF:AuthAgent")
            current = auth_agent
            continue
        # ---------- End FAST-PATH ----------

        try:
            # Fall back to agent reasoning (with guardrails)
            result = Runner.run_sync(starting_agent=current, input=user_input, context=ctx)
            out = process_llm_output(result.final_output, ctx)
            print("\n🧠 Final:", out)

            # Handoffs + safety
            if "HANDOFF:AuthAgent" in out or not ctx.authenticated:
                current = auth_agent
            elif "HANDOFF:TriageAgent" in out:
                current = triage_agent
            elif "HANDOFF:BalanceAgent" in out:
                current = balance_agent if ctx.authenticated else auth_agent
            elif "HANDOFF:WithdrawAgent" in out:
                current = withdraw_agent if ctx.authenticated else auth_agent
            else:
                current = auth_agent if not ctx.authenticated else triage_agent

        except InputGuardrailTripwireTriggered as e:
            info = _extract_guardrail_info(e)  # type: BankInputCheck | None
            reason = getattr(info, "reason", "Input blocked by guardrail.")
            handoff = getattr(info, "handoff", None)
            print("\n🧠 Final:", reason, ("→ " + handoff if handoff else ""))
            if handoff == "HANDOFF:AuthAgent" or not ctx.authenticated:
                current = auth_agent

        except OutputGuardrailTripwireTriggered as e:
            info = _extract_guardrail_info(e)  # type: BankOutputCheck | None
            reason = getattr(info, "reason", "Output blocked by guardrail.")
            print("\n🧠 Final: (blocked) ", reason)
            # stay on current or route to triage if desired
