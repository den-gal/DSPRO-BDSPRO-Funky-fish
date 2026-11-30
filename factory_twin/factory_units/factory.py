import time

from broadcast import Broadcast
from camera import Camera
from high_bay_warehouse import HighBayWarehouse
from input_station import InputStation
from multiprocessing_station import MultiprocessingStation
from output_station import OutputStation
from sorting_line import SortingLine
from factory_twin.topic_parsers.topic_parser import TopicParser
from unit import Unit
from vacuum_gripper_robot import VacuumGripperRobot
from order import Order
from typing import Dict


class Factory(Unit):
    """
    Factory Unit that reflects the state of the Fisher Factory itself
    """
    def __init__(self,
                 settings:Dict[str,str],
                 name:str = "Factory",
                 station: str = "fct",
                 code: int = 1,
                 target: str = "",
                 description: str = "",
                 active: bool = False) -> None:
        super().__init__(name, station, code, target, description, active)
        self.gas_resistance = None
        self.iaq_accuracy = None
        self.air_quality_index = None
        self.raw_humidity = None
        self.raw_temperature = None
        self.pressure = None
        self.humidity = None
        self.temperature = None
        self.order = None
        self.settings = settings
        self.hardware_model = ""
        self.software_name = ""
        self.software_version = ""
        self.hardware_id = 0
        self.message = ""
        self.units = {
            "camera": Camera(),
            "factory": self,
            "high_bay_warehouse": HighBayWarehouse(),
            "input_station": InputStation(),
            "multy_processing_station": MultiprocessingStation(),
            "output_station": OutputStation(),
            "sorting_line": SortingLine(),
            "vacuum_suction_robot": VacuumGripperRobot()
        }
        self.topics = {
            # Todo: W1 connection point
            "topic_name": TopicParser("topic_name")
        }
        self.broadcast = Broadcast(self.units, self.topics)

    def receive_signal(self, signal: Dict[str, str|float|int]) -> None:
        if signal["topic_name"] == "factory_broadcast":
            self.hardware_model = str(signal["hardwareModel"])
            self.software_name = str(signal["softwareName"])
            self.software_version = str(signal["softwareVersion"])
            self.hardware_id = int(signal["hardwareId"])
            self.message = str(signal["message"])
            self.make_active(actual_active_timestamp=float(signal["ts"]))
        elif signal["topic_name"] == "factory_bme680":
            self.actual_active_timestamp = float(signal["ts"])
            self.active_timestamp = time.time()
            self.temperature = float(signal["t"])
            self.humidity = float(signal["h"])
            self.pressure = float(signal["p"])
            self.raw_temperature = float(signal["rt"])
            self.raw_humidity = float(signal["rh"])
            self.air_quality_index = float(signal["iaq"])
            self.iaq_accuracy = float(signal["aq"])
            self.gas_resistance = float(signal["gr"])
        elif signal["topic_name"] == "factory_order":
            self.order = Order(
                state=str(signal["state"]),
                type_=str(signal["type"]),
                actual_timestamp=float(signal["ts"])
            )
