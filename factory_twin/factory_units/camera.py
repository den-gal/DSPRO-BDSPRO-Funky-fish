from typing import Dict
from unit import Unit


class Camera(Unit):
    """
    Camera unit that is able to rotate
    """
    def __init__(self,
                 name: str = "Camera",
                 station: str = "ptu",
                 code: int = 1,
                 target: str = "",
                 description: str = "",
                 active: bool = False) -> None:
        super().__init__(name, station, code, target, description, active)
        self.pan = float(0)
        self.tilt = float(0)
        # Todo: W4 connection point

    def receive_signal(self, signal: Dict[str, str|float|int]) -> None:
        """
        Handles signal received by Camera unit

        Args:
            signal: signal message with information from the Camera unit
        """
        if signal["topic_name"] == "factory_station_state":
            self.set_factory_state(signal)
        elif signal["topic_name"] == "factory_ptu_pos":
            self.pan = float(signal["pan"])
            self.tilt = float(signal["tilt"])
            self.make_active(actual_active_timestamp=float(signal["ts"]))
        else:
            self.topic_is_not_supported(str(signal["topic_name"]))
