"""Editor definitions for the camera firmware API used by esp32_cam."""

class FrameSize:
    QQVGA: int
    QVGA: int

class PixelFormat:
    GRAYSCALE: int
    JPEG: int

class GrabMode:
    LATEST: int

class Camera:
    def __init__(
        self, *, frame_size: int, pixel_format: int, fb_count: int = ...,
        jpeg_quality: int = ..., grab_mode: int = ...
    ) -> None: ...
    def reconfigure(
        self, *, frame_size: int = ..., pixel_format: int = ..., fb_count: int = ...
    ) -> None: ...
    def capture(self) -> memoryview: ...
    def free_buffer(self) -> None: ...
    def deinit(self) -> None: ...
