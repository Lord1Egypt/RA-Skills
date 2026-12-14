"""Load an explicitly chosen local model and convert a prepared image."""

from hashlib import sha256

from .sound_classifier import open_local


def read_pinned_model(path, size, digest):
    with open_local(path, size) as stream:
        content = stream.read(size + 1)
    if len(content) != size or sha256(content).hexdigest() != digest:
        raise ValueError("Select the documented model release and checksum.")
    return content


def mediapipe_image(photo):
    import mediapipe as mp
    import numpy as np

    return mp.Image(image_format=mp.ImageFormat.SRGB, data=np.asarray(photo))
