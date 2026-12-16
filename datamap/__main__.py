import sys

from datamap.cli import main
from datamap.safety import install_excepthook

install_excepthook(debug="--debug" in sys.argv)
raise SystemExit(main())
