"""Stop all local Streamlit servers while leaving other Python jobs alone."""
import os
import re
import signal
import subprocess


if __name__ == "__main__":
    processes = subprocess.check_output(["ps", "-axo", "pid=,command="], text=True)
    pattern = re.compile(r"(?:^|\s)-m\s+streamlit(?:\s|$)|(?:^|\s)(?:\S*/)?streamlit\s+run(?:\s|$)")
    stopped = []
    for line in processes.splitlines():
        pid, command = line.strip().split(None, 1)
        if int(pid) != os.getpid() and pattern.search(command):
            try:
                os.kill(int(pid), signal.SIGTERM)
                stopped.append(int(pid))
            except ProcessLookupError:
                pass
    print(f"Stopped Streamlit server PIDs: {stopped}" if stopped else "No Streamlit servers are running.")
