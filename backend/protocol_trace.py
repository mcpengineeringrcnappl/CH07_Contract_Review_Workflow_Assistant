"""Record the synthetic lab's actual stdio envelopes; never use with real data."""

import json
import subprocess
import sys
import threading
from pathlib import Path


def relay(source, destination, direction, transcript, lock):
    for line in source:
        message = json.loads(line)
        with lock:
            transcript.write(json.dumps({"direction": direction, "message": message}) + "\n")
            transcript.flush()
        destination.write(line)
        destination.flush()
    destination.close()


def record(path):
    lock = threading.Lock()
    with path.open("w") as transcript:
        child = subprocess.Popen([sys.executable, str(Path(__file__).with_name("protocol_lab.py")), "--server"],
                                 stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        incoming = threading.Thread(target=relay, args=(sys.stdin, child.stdin, "client -> server", transcript, lock), daemon=True)
        incoming.start()
        try:
            relay(child.stdout, sys.stdout, "server -> client", transcript, lock)
            child.wait(timeout=10)
        finally:
            if child.poll() is None:
                child.kill()
                child.wait()


if __name__ == "__main__":
    record(Path(sys.argv[1]))