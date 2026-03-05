from typing import Any, Dict

def process_event(event: Dict[str, Any]) -> Dict[str, Any]:
    """
    Perform whatever transformation/validation you need on the
    incoming Kafka payload.  Return a dict that can be appended
    to the batch and eventually exported.
    """
    # …your real processing logic here…
    # for now just echo the payload
    return event