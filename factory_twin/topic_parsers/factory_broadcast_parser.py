from topic_parser import TopicParser
from typing import List, Dict


class FactoryBroadcastParser(TopicParser):
    """"""

    def __init__(self, units_for_topic: List[str],
                 fabric_units: Dict,
                 topic_name: str = "factory_broadcast"):
        super().__init__(topic_name, units_for_topic, fabric_units)