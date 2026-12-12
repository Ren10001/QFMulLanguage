"""Fetch pinned Java dependencies and synchronize Edge protocol constants from the vendored package."""
from hashlib import sha1, sha256
import json
from pathlib import Path
import shutil
import sys
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
VENDOR = ROOT.parent / "musicLib" / "vendor" / "microsoft"
sys.path.insert(0, str(VENDOR))
from edge_tts import drm, constants

LIBS = ROOT / "libs"
LIBS.mkdir(exist_ok=True)
DEPENDENCIES = {
    "Java-WebSocket-1.6.0.jar": "org/java-websocket/Java-WebSocket/1.6.0/Java-WebSocket-1.6.0.jar",
    "slf4j-api-2.0.17.jar": "org/slf4j/slf4j-api/2.0.17/slf4j-api-2.0.17.jar",
    "slf4j-nop-2.0.17.jar": "org/slf4j/slf4j-nop/2.0.17/slf4j-nop-2.0.17.jar",
}
checksums = {}
for name, suffix in DEPENDENCIES.items():
    destination = LIBS / name
    if not destination.exists():
        url = "https://repo.maven.apache.org/maven2/" + suffix
        with urlopen(url, timeout=30) as reply:
            data = reply.read()
        with urlopen(url + ".sha1", timeout=30) as reply:
            digest = reply.read().decode().split()[0]
        if sha1(data).hexdigest() != digest:
            raise ValueError("Dependency checksum mismatch: " + name)
        destination.write_bytes(data)
    print(name, sha256(destination.read_bytes()).hexdigest())
    checksums[name] = sha256(destination.read_bytes()).hexdigest()
(LIBS / "checksums.json").write_text(json.dumps(checksums, indent=2), encoding="utf-8")

def array(values):
    return "{" + ",".join(f"0x{x:08x}" for x in values) + "}"

data = "// Generated from edge-tts 7.3.1; LGPL-3.0. See MicrosoftSpeech.LICENSE.txt.\npackage cn.study.cantonese;\nfinal class EdgeConstants {\n"
data += f'    static final String TOKEN = "{constants.TRUSTED_CLIENT_TOKEN}";\n'
data += f'    static final String VERSION = "{constants.SEC_MS_GEC_VERSION}";\n'
for java_name, python_name in (("INITIAL", "_SHA256_INITIAL"), ("STATE", "_SHA256_STATE"),
                               ("SCHEDULE", "_SHA256_SCHEDULE"), ("K", "_SHA256_ROUND_CONSTANTS")):
    data += f"    static final int[] {java_name} = {array(getattr(drm, python_name))};\n"
data += "    static final int[][] CS = {" + ",".join(array(pair) for pair in drm._CS64_COEFFICIENTS) + "};\n}\n"
(ROOT / "src/cn/study/cantonese/EdgeConstants.java").write_text(data, encoding="utf-8")
license_source = next(VENDOR.glob("edge_tts-*.dist-info/licenses/LICENSE"))
notice = "edge-tts 7.3.1: https://github.com/rany2/edge-tts\nEdgeToken.java is an adapted Java implementation of edge_tts/drm.py (LGPL-3.0).\n" + license_source.read_text(encoding="utf-8")
(ROOT / "assets/vendor/MicrosoftSpeech.LICENSE.txt").write_text(notice, encoding="utf-8")
for name, url in {
    "Java-WebSocket.LICENSE.txt": "https://raw.githubusercontent.com/TooTallNate/Java-WebSocket/v1.6.0/LICENSE",
    "slf4j.LICENSE.txt": "https://raw.githubusercontent.com/qos-ch/slf4j/v_2.0.17/LICENSE.txt",
}.items():
    with urlopen(url, timeout=30) as reply:
        (ROOT / "assets/vendor" / name).write_bytes(reply.read())
