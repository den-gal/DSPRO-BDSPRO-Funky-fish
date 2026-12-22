"""What the factory is doing: the state of each station, the rack, the order, and how an order changes them.

Nothing here knows MQTT, a clock or a picture. Whoever uses it brings the time: the mock factory
(factory_io.sim.mock_factory) lets an order run and sends what follows from it, a digital twin can
follow the real factory with the same states.
"""
