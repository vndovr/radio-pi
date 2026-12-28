"""Stands in for mpv: makes no sound, and writes down what it was told.

The address of the stream decides what happens: "broken" fails at once, "ending" ends
normally, and anything else plays until it is stopped.
"""

import json
import os
import socket
import sys


def log(**record) -> None:
    with open(os.environ["FAKE_MPV_LOG"], "a", encoding="utf-8") as file:
        file.write(json.dumps(record) + "\n")


arguments = sys.argv[1:]
stream_url = arguments[-1]
log(arguments=arguments)
if "broken" in stream_url:
    sys.exit(2)
if "ending" in stream_url:
    sys.exit(0)

socket_path = next(item.split("=", 1)[1] for item in arguments if item.startswith("--input-ipc-server="))
with socket.socket(socket.AF_UNIX) as server:
    server.bind(socket_path)
    server.listen()
    while True:
        connection, _ = server.accept()
        with connection, connection.makefile("rw") as stream:
            for line in stream:
                log(command=json.loads(line)["command"])
                # The real mpv mixes events with its answers.
                stream.write('{"event": "audio-reconfig"}\n{"error": "success"}\n')
                stream.flush()
