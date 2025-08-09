def valid_account(acc: str) -> bool:
    return isinstance(acc, str) and acc.isdigit() and len(acc) == 10

def valid_pin(pin: str) -> bool:
    return isinstance(pin, str) and pin.isdigit() and len(pin) == 4
