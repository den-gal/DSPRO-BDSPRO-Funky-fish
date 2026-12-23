"""What the factory is doing: the state of each station, the rack, the order, and how an order changes them.

Nothing here knows MQTT, a clock or a picture. Whoever uses it brings the time: the virtual factory
(factory_io.sim.virtual_factory) lets an order run and sends what follows from it, a digital twin can
follow the real factory with the same states.
"""
