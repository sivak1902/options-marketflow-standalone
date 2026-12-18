"""Keep broker SDK logs outside the source repository."""
import os
from pathlib import Path

def sdk_log_path():
    root = Path(os.environ.get('LOCALAPPDATA') or os.environ.get('XDG_STATE_HOME') or Path.home()/'.local'/'state')
    directory = root/'OptionsMarketFlow'/'logs'
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    return str(directory)+os.sep
