import time

from unit import Unit
from typing import Dict
from workpiece import Workpiece


class OutputStation(Unit):
    """
    Output station unit stores requested cargo
    """
    def __init__(self,
                 name: str = "Output station",
                 station: str = "dso",
                 code: int = 1,
                 target: str = "",
                 description: str = "",
                 active: bool = False) -> None:
        super().__init__(name, station, code, target, description, active)
        self.work_piece = None

    def receive_signal(self, signal: Dict[str, str|float|int]) -> None:
        """
        Handles signal received by Output unit

        Args:
            signal: signal message with information from the Output unit
        """
        if signal["topic_name"] == "factory_station_state":
            self.set_factory_state(signal)
        elif signal["topic_name"] == "factory_nfc_ds":
            self.work_piece = Workpiece(workpiece_id=int(signal["workpiece_id"]),
                                        workpiece_type=str(signal["workpiece_type"]),
                                        workpiece_state=str(signal["workpiece_state"]))
            self.active_timestamp = time.time()
            self.actual_active_timestamp = signal["timestamp"]
        else:
            self.topic_is_not_supported(str(signal["topic_name"]))