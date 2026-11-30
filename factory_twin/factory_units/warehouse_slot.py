from workpiece import Workpiece
from typing import Dict

POS_DICT = {0: "A", 1: "B", 2: "C"}

class WarehouseSlot:
    """
    Warehouse slot part that keeps track of the state of workpieces
    """
    def __init__(self):
        self.work_pieces = [[None for _ in range(3)] for _ in range(3)]

    def update_slot(self, signal: Dict[str, str|float|int]) -> bool:
        """
        Updates the state of the slot according the information from the signal

        Args:
             signal: signal message with information from the High-bay warehouse unit
        Returns:
            to_update: boolean to indicate if the Warehouse slot has been updated or not
        """
        to_update = False
        for i in range(len(self.work_pieces)):
            for j in range(len(self.work_pieces[i])):
                if signal[f"slot{i*3 + j}_location"]:
                    if self.work_pieces[i][j] is None:
                        self.work_pieces[i][j] = Workpiece(
                            workpiece_id=str(signal[f"slot{i*3 + j}_workpiece_id"]),
                            workpiece_type=str(signal[f"slot{i*3 + j}_workpiece_type"]),
                            workpiece_state= str(signal[f"slot{i*3 + j}_workpiece_state"])
                        )
                        to_update = True
                else:
                    if self.work_pieces[i][j] is not None:
                        to_update = True
                        self.work_pieces[i][j] = None
        return to_update




