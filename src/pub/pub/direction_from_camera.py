# import needs fixing maybe?
from picamera2 import Picamera2, Preview
import numpy as np
import cv2
import time

WIDTH = 1640
HEIGHT = 1232

SHRUNKWIDTH = 640
SHRUNKHEIGHT = 480

class CameraWorker:
    def __init__(self):
        self.picam2 = Picamera2()
        config = self.picam2.create_still_configuration(
                # NOTE: DO NOT CHANGE THE FORMAT TO RGB-ORDERED, RGB888 IS WHAT WE WANT
                main={"size": (WIDTH, HEIGHT), "format": "RGB888"}, queue=False
        )
        self.picam2.configure(config)
        self.picam2.start()

    def getImage(self):
        return self.picam2.capture_array()  # of shape (HEIGHT, WIDTH, 3), in BGR order


class ImageProcessor:
    def __init__(
        self,
        # color to target, each 0-255
        targetR=255,
        targetG=0,
        targetB=0,
        # what x, y on the image represents a centered point
        centerX=WIDTH / 2,
        centerY=HEIGHT / 2,
        # angle (degrees) off of the center point that relative angles are measured from
        # 0 is straight right of center, increasing counterclockwise (90 is straight up)
        baseAngle=0,

    ):
        self.targetR = targetR / 255
        self.targetG = targetG / 255
        self.targetB = targetB / 255

        self.centerX = centerX
        self.centerY = centerY

        self.baseAngle = baseAngle

    def highlighted(self, image, blur=True):
        """
        given a RGB888 image of dimensions (HEIGHT, WIDTH, 3) in BGR order 
        
        returns a 'highlighted' float32 version that prioritizes targetted colors
        and disincentivizes untargeted colors

        if blur, the result is gaussian blurred so single noisy pixels are smoothed out
        """
        b, g, r = cv2.split(image)

        # gets their distance from 255/2, represents how strongly we want each color
        # white light will be discounted twice if the color we want is pure
        # (for pure red: r - g - b, so whites/grays score negative and black scores 0)
        r = np.float32(2 * self.targetR - 1) * r.astype(np.float32)
        g = np.float32(2 * self.targetG - 1) * g.astype(np.float32)
        b = np.float32(2 * self.targetB - 1) * b.astype(np.float32)

        highlight = r + g + b

        # blurring after highlighting gives the same result as blurring before (both are
        # weighted sums), but only blurs one channel instead of three
        if blur:
            highlight = cv2.GaussianBlur(highlight, (7, 7), 0)

        # add the single channel axis back so the shape is (HEIGHT, WIDTH, 1) either way
        return highlight[:, :, np.newaxis]

    def shrunk(self, image):
        """
        given a RGB888 image in BGR order

        returns the image shrunk to SHRUNKWIDTHxSHRUNKHEIGHT
        """

        # shouldn't lose any detectable red if using INTER_AREA
        return cv2.resize(image, (SHRUNKWIDTH, SHRUNKHEIGHT), interpolation=cv2.INTER_AREA)
        

    def targetPoint(self, image, shrink=True):
        """
        given a RGB888 image of dimensions (HEIGHT, WIDTH, 3) in BGR order

        returns the (x, y) of the most 'targeted' point in the image,
        or None if nothing in the image is targeted
        """
        # shrink to shorten processing times, shouldn't have an accuracy cost
        if shrink:
            image = self.shrunk(image)
        highlight = self.highlighted(image, blur=True)[:, :, 0]

        # flat index of the strongest point, converted back to (row, col)
        y, x = np.unravel_index(np.argmax(highlight), highlight.shape)

        # nothing leans towards the target color, so there is no target
        if highlight[y, x] <= 0:
            return None

        x, y= int(x), int(y)
        if shrink:
            x, y = int(x * WIDTH / SHRUNKWIDTH), int(y * HEIGHT / SHRUNKHEIGHT)
        return x, y

    def angleToTarget(self, image):
        """
        given a RGB888 image of dimensions (HEIGHT, WIDTH, 3) in BGR order

        returns the angle (degrees) from the center point to the target point,
        0 is straight right of center, increasing counterclockwise, in the range (-180, 180]
        returns None if there is no target
        """
        target = self.targetPoint(image)
        if target is None:
            return None

        x, y = target
        dx = x - self.centerX
        # image y grows downwards, flip it so up is positive
        dy = self.centerY - y

        return float(np.degrees(np.arctan2(dy, dx)))

    def relativeAngle(self, image):
        """
        given a RGB888 image of dimensions (HEIGHT, WIDTH, 3) in BGR order

        returns the angle (degrees) of the target point relative to baseAngle,
        positive is counterclockwise of baseAngle, in the range (-180, 180]
        returns None if there is no target
        """
        angle = self.angleToTarget(image)
        if angle is None:
            return None

        # wrap the difference back into (-180, 180]
        relative = (angle - self.baseAngle) % 360
        if relative > 180:
            relative -= 360

        return relative

    def relativeVector(self, image):
        """
        given a RGB888 image of dimensions (HEIGHT, WIDTH, 3) in BGR order

        returns (angle, distance) of the target point, where angle (degrees) is relative to
        baseAngle in the range (-180, 180] and distance is pixels from the center point
        returns None if there is no target
        """
        target = self.targetPoint(image)
        if target is None:
            return None

        x, y = target
        dx = x - self.centerX
        # image y grows downwards, flip it so up is positive
        dy = self.centerY - y

        # wrap the difference back into (-180, 180]
        relative = (float(np.degrees(np.arctan2(dy, dx))) - self.baseAngle) % 360
        if relative > 180:
            relative -= 360

        return relative, np.hypot(dx, dy)
