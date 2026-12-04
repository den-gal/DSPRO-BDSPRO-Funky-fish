import time

class Order:
    def __init__(self,
                 state:str,
                 actual_timestamp: float,
                 type_: str) -> None:
        self.state = state
        self.actual_timestamp = actual_timestamp
        self.timestamp = time.time()
