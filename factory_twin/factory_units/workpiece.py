class Workpiece:
    """
    Workpiece of the factory, it is carried throughout all factory units
    """
    def __init__(self,
                 workpiece_id: str,
                 workpiece_type: str|None,
                 workpiece_state: str|None):
        self.workpiece_id = workpiece_id
        self.workpiece_type = workpiece_type
        self.workpiece_state = workpiece_state