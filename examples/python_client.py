"""Minimal read-only example using the reusable XHSClient facade."""

from xhs_cli.client import XHSClient
from xhs_cli.session import SessionStore


def main() -> None:
    client = XHSClient(SessionStore())
    try:
        me = client.call(client.pc.get_user_me)
        print("me:", (me or {}).get("data", {}).get("nickname"))
    finally:
        client.close()


if __name__ == "__main__":
    main()
