import sys

from app.main import main


if __name__ == "__main__":
    raise SystemExit(main(smoke_test=sys.argv[1:] == ["--smoke-test"]))
