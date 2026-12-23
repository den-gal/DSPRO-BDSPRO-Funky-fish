"""The picture that the pan-tilt camera would take, drawn by an open page of the factory model.

ModelView is a frame source of the virtual camera. It has no renderer of its own: the page /factory
already draws the model through the lens of the station's camera, with the graphics card of the
browser and with everything that moves there. So the page is asked for a picture whenever one
is due, and hands it over with its question for the next one.

    virtual camera --view(position)--> ModelView <--exchange()-- page, one request at a time

A slow page gives fewer pictures, no page gives none. Then i/cam is silent, as when the real
camera is off.
"""

import re
import threading
from typing import Literal

from factory_io.camera.ptu_position import PtuPosition

PICTURE_PATH = "/camera_picture"
# Names the page that asks. It also keeps other sites out: a browser sends a header of our own
# only to the site that the page came from.
PAGE_HEADER = "X-Factory-Page"
# Far more than a frame needs: those of the real camera have 6 to 15 kB, ours about 25 kB.
LARGEST_PICTURE_BYTES = 1 << 20
# The "data" of an i/cam message: a JPEG begins with these letters in base64.
PICTURE = re.compile(r"data:image/jpeg;base64,/9j/[A-Za-z0-9+/]+={0,2}")

# How long the virtual camera waits for the picture it has just asked for. A page with a graphics card
# answers within this; a later picture goes out with the next frame. It is short because
# the same thread publishes the position.
PICTURE_WAIT_S = 0.1

# draw: a picture is wanted now. wait: none so far, ask again. replaced: another page draws now.
# none: nobody here takes pictures.
Answer = Literal["draw", "wait", "replaced", "none"]


class ModelView:
    """Hands the wish for a picture from the thread of the virtual camera to the page, and the picture back."""

    def __init__(self, wait_s: float = PICTURE_WAIT_S) -> None:
        self._wait_s = wait_s
        self._changed = threading.Condition()
        self._wanted = False
        self._picture: str | None = None
        # The page that draws: the one opened last. Two open pages can show two different factories.
        self.page: str | None = None
        self._former_pages: set[str] = set()

    def __call__(self, position: PtuPosition) -> str | None:
        """The picture for one i/cam message, or None. Each picture is handed out once.

        position is not used: the page follows the pose of the virtual camera itself.
        """
        with self._changed:
            self._wanted = True
            self._changed.notify_all()
            self._changed.wait_for(lambda: self._picture is not None, self._wait_s)
            picture, self._picture = self._picture, None
        return picture

    def exchange(self, page: str, picture: str, timeout_s: float) -> Answer:
        """Take the picture of a page, if it has one, and tell it when to draw the next.

        picture is the data URI of an i/cam message, or ''.
        """
        with self._changed:
            if page in self._former_pages:
                return "replaced"
            if page != self.page:
                if self.page is not None:
                    self._former_pages.add(self.page)
                self.page = page
                self._picture = None
                self._changed.notify_all()
            if PICTURE.fullmatch(picture):
                self._picture = picture
                self._changed.notify_all()
            self._changed.wait_for(lambda: self._wanted or self.page != page, timeout_s)
            if self.page != page:
                return "replaced"
            if not self._wanted:
                return "wait"
            self._wanted = False
            return "draw"
