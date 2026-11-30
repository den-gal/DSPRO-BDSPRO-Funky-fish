from typing import Dict
from unit import Unit


class VacuumGripperRobot(Unit):
    """
    Vacuum gripper robot unit that grabs the cargo and transports it between the stations
    """
    def __init__(self,
                 name: str = "Vacuum station robot",
                 station: str = "vgr",
                 code: int = 1,
                 target: str = "",
                 description: str = "",
                 active: bool = False) -> None:
        super().__init__(name, station, code, target, description, active)

    def receive_signal(self, signal: Dict[str, str|float|int]) -> None:
        """
        Handles signal received by Vacuum gripper robot unit

        Args:
            signal: signal message with information from the Vacuum gripper robot unit
        Returns:
            None
        """
        if signal["topic_name"] == "factory_station_state":
            self.set_factory_state(signal)
        else:
            self.topic_is_not_supported(str(signal["topic_name"]))
