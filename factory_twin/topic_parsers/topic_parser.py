class TopicParser:
    """
        Template class for parsers of the topics from the MQTT.
    """
    def __init__(self, topic_name: str):
        self.topic_name = topic_name
        # Todo: W1 connection point