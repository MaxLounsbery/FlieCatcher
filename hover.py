import logging
from threading import Event
import sys
import time

import warnings

warnings.filterwarnings(
    "ignore",
    message=".*Using legacy TYPE_HOVER_LEGACY.*",
    category=DeprecationWarning,
    module=r"cflib\.crazyflie\.commander"
)


import cflib.crtp
from cflib.crazyflie import Crazyflie
from cflib.crazyflie.syncCrazyflie import SyncCrazyflie
from cflib.positioning.motion_commander import MotionCommander
from cflib.utils import uri_helper

URI = uri_helper.uri_from_env(default='radio://0/21/2M/E7E7E7E7E7')

import warnings

warnings.filterwarnings(
    "ignore",
    message=".*Using legacy TYPE_HOVER_LEGACY.*",
    category=DeprecationWarning,
    module=r"cflib\.crazyflie\.commander"
)




deck_attached_event = Event()

logging.basicConfig(level=logging.ERROR)


TURN_FACTOR = 60
LATERAL_FACTOR = 1
VERTICAL_FACTOR = 0.5
DEFAULT_HEIGHT = 0.5

def take_off_simple(scf):
    with MotionCommander(scf, default_height=DEFAULT_HEIGHT) as mc:
        while True:

            match input("Enter command:"):
                case "fwd":
                    mc.forward(LATERAL_FACTOR)
                case "bwd":
                    mc.backward(LATERAL_FACTOR)
                case "left":
                    mc.turn_left(TURN_FACTOR)
                case "right":
                    mc.turn_right(TURN_FACTOR)
                case "up":
                    mc.up(VERTICAL_FACTOR)
                case "down":
                    mc.down(VERTICAL_FACTOR)
                case "q":
                    mc.stop()
                    break
                case _:
                    pass

            time.sleep(0.05)

def param_deck_flow(name, value_str):
    ...

if __name__ == '__main__':
    cflib.crtp.init_drivers()

    with SyncCrazyflie(URI, cf=Crazyflie(rw_cache='./cache')) as scf:

        scf.cf.param.add_update_callback(group='deck', name='bcFlow2',
                                         cb=param_deck_flow)
        time.sleep(1)

        # if not deck_attached_event.wait(timeout=5):
        #     print('No flow deck detected!')
        #     sys.exit(1)

        # Arm the Crazyflie
        scf.cf.supervisor.send_arming_request(True)
        time.sleep(1.0)

        take_off_simple(scf)


