"""Run a command on GitHub Actions and put the end of its output in an annotation."""
import subprocess
import sys

done = subprocess.run(sys.argv[1:], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                      text=True, errors='replace')
print(done.stdout, flush=True)
tail = done.stdout[-3500:].replace('%', '%25').replace('\r', '').replace('\n', '%0A')
print(f"::{'error' if done.returncode else 'notice'} title={' '.join(sys.argv[-2:])}::{tail}")
sys.exit(done.returncode)
