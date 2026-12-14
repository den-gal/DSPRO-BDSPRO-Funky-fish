from typing import Dict, List

class TopicParser:
    """
        Template class for parsers of the topics from the MQTT.
    """
    def __init__(self, topic_name: str, units_for_topic: List[str], fabric_units: Dict):
        self.topic_name = topic_name
        self.units_for_topic = units_for_topic
        self.fabric_units = fabric_units

    def method_is_not_implemented(self, method_name: str) -> NotImplementedError:
        """
        Sends error because particular method is not implemented for the unit but is requested

        Args:
            method_name: name of the method which needs to be implemented
        Returns:
            NotImplementedError: error message regarding the method not being implemented
        """
        raise NotImplementedError(f"This {self.topic_name} topic parser must implement {method_name} method ")

    def parse_topic(self, structured_topic_message: Dict[str, str]) -> None:
        """
        Parses the message and chooses the receiving unit and calls its method receive_signal
        Args:
            structured_topic_message: json with data from MQTT message for this topic
        Returns:
            None
        """
        self.method_is_not_implemented("parse_topic")
