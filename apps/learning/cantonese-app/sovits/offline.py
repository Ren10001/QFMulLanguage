"""Run the local voice model with outbound network access disabled."""

import ipaddress
import os
from pathlib import Path
import runpy
import sys


def allow_loopback_only():
    for name in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_DATASETS_OFFLINE"):
        os.environ[name] = "1"

    def check_host(host):
        if isinstance(host, bytes):
            host = host.decode("ascii")
        if host in (None, "localhost"):
            return
        try:
            local = ipaddress.ip_address(host).is_loopback
        except ValueError:
            local = False
        if not local:
            raise PermissionError("The local voice model can only connect to loopback addresses")

    def audit(event, arguments):
        if event in ("socket.connect", "socket.sendto", "socket.getnameinfo"):
            address = arguments[0] if event == "socket.getnameinfo" else arguments[1]
            if isinstance(address, tuple):
                check_host(address[0])
        elif event in ("socket.getaddrinfo", "socket.gethostbyname", "socket.gethostbyaddr"):
            check_host(arguments[0])

    sys.addaudithook(audit)


if __name__ == "__main__":
    allow_loopback_only()
    engine = Path(sys.argv.pop(1)).resolve()
    sys.path.insert(0, str(engine.parent / "GPT_SoVITS"))
    from pronunciation import configure_cantonese

    configure_cantonese()
    runpy.run_path(str(engine), run_name="__main__")
