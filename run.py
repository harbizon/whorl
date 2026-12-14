"""Double-click or run `python run.py` to start Whorl and open it in the browser.
Needs only Python 3.10+; no packages to install."""
import sys

from whorl.__main__ import main

if __name__ == "__main__":
    sys.exit(main(["serve", "--open"] + sys.argv[1:]))
