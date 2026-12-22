"""The stations of the factory, from fischertechnik's CAD of the 9 V factory.

No CAD of the 24 V factory is public. The mechanics are the same in both as far as our photos show; what is
different is said in the module of each station. Each module has build(factory, cad). cad.py reads the CAD.
"""

import bpy

from stations import cylinders, dps, hbw, mpo, sld, ssc, vgr
from stations.cad import Cad


def build(factory: bpy.types.Object) -> None:
    """Hang the stations below factory. The scene must hold nothing else."""
    cad = Cad()
    cylinders.rods_apart(cad)
    for station in (hbw, vgr, dps, mpo, ssc, sld):
        station.build(factory, cad)
    cad.close()
