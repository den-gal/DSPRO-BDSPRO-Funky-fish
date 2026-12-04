from unit import Unit
from workpiece import Workpiece
from typing import Dict


class SortingLine(Unit):
    """
    Sorting line unit that sorts workpiece by the color
    """
    def __init__(self,
                 name: str = "Sorting line",
                 station: str = "sld",
                 code: int = 1,
                 target: str = "",
                 description: str = "",
                 active: bool = False) -> None:
        super().__init__(name, station, code, target, description, active)
        self.work_piece = None

    def receive_signal(self, signal: Dict[str, str|float|int]) -> None:
        """
        Handles signal received by Sorting line unit

        Args:
            signal: signal message with information from the Sorting line unit
        """
        if signal["topic_name"] == "factory_station_state":
            self.set_factory_state(signal)
        elif signal["topic_name"] == "factory_nfc_ds":
            self.work_piece = Workpiece(workpiece_id=int(signal["workpiece_id"]),
                                        workpiece_type=str(signal["workpiece_type"]),
                                        workpiece_state=str(signal["workpiece_state"]))
        else:
            self.topic_is_not_supported(str(signal["topic_name"]))