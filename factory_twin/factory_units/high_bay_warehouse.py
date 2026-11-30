from unit import Unit
from warehouse_slot import WarehouseSlot
from typing import Dict

class HighBayWarehouse(Unit):
    """
    High-bay warehouse unit that combines environment sensor and warehouse that stores the cargo
    """
    def __init__(self,
                 name:str = "High-bay warehouse",
                 station: str = "hbw",
                 code: int = 1,
                 target: str = "",
                 description: str = "",
                 active: bool = False) -> None:
        super().__init__(name, station, code, target, description, active)
        self.warehouse_slot = WarehouseSlot()

    def receive_signal(self, signal: Dict[str, str|float|int]) -> None:
        """
        Handles signal received by High-bay warehouse unit

        Args:
            signal: signal message with information from the High-bay warehouse unit
        Returns:
            None
        """
        if signal["topic_name"] == "factory_station_state":
            self.set_factory_state(signal)
        elif signal["topic_name"] == "factory_stock":
            needs_update_of_frontend = self.warehouse_slot.update_slot(signal)
        else:
            self.topic_is_not_supported(str(signal["topic_name"]))
