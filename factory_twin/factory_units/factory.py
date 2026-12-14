import time

from factory_twin.topic_parsers import *
from factory_twin.factory_units import *
from typing import Dict


class Factory(Unit):
    """
    Factory Unit that reflects the state of the Fisher Factory itself
    """
    def __init__(self,
                 settings:Dict[str, str],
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
            "factory_bme680": FactoryBME680Parser(fabric_units=self.units, units_for_topic=["factory"]),
            "factory_broadcast": FactoryBroadcastParser(fabric_units=self.units, units_for_topic=["factory"]),
            "factory_ldr": FactoryLdrParser(fabric_units=self.units, units_for_topic=["factory"]),
            "factory_nfc_ds_local": FactoryNfcDsLocalParser(fabric_units=self.units,
                                                            units_for_topic=["input_station", "output_station"]),
            "factory_nfc_ds": FactoryNfcDsParser(fabric_units=self.units, units_for_topic=["sorting_line"]),
            "factory_order": FactoryOrderParser(fabric_units=self.units, units_for_topic=["factory"]),
            "factory_ptu_pos": FactoryPtuPosParser(fabric_units=self.units, units_for_topic=["camera"]),
            "factory_station_state": FactoryStationStateParser(fabric_units=self.units,
                units_for_topic=["camera", "factory", "high_bay_warehouse", "input_station", "multy_processing_station",
                                 "output_station", "sorting_line", "vacuum_suction_robot"]),
            "factory_stock": FactoryStockParser(fabric_units=self.units, units_for_topic=["high_bay_warehouse"])
        }
        self.broadcast = Broadcast(self.settings, self.units, self.topics)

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
