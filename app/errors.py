"""Errors the page knows how to explain.

The API sends only a code. The words live in the page, which is translated.
"""


class AppError(Exception):
    status_code = 500
    code = "internal"


class InvalidStreamError(AppError):
    status_code = 422
    code = "invalid_stream"


class DirectoryError(AppError):
    status_code = 502
    code = "directory_failed"


class DeviceOffError(AppError):
    status_code = 503
    code = "device_off"


class MpvMissingError(AppError):
    status_code = 503
    code = "mpv_missing"
