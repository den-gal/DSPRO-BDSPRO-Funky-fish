from unit import Unit
from typing import Dict


class MultiprocessingStation(Unit):
    """
    Multy-processing station unit that simulates the processing od the cargo
    """
    def __init__(self,
                 name: str = "Multy-processing station",
                 station: str = "mpo",
                 code: int = 1,
                 target: str = "",
                 description: str = "",
                 active: bool = False) -> None:
        super().__init__(name, station, code, target, description, active)

    def receive_signal(self, signal: Dict[str, str|float|int]) -> None:
        """
        Handles signal received by Multy-processing station unit

        Args:
            signal: signal message with information from the Multy-processing station unit
        """
        if signal["topic_name"] == "factory_station_state":
            self.set_factory_state(signal)
        else:
            self.topic_is_not_supported(str(signal["topic_name"]))
