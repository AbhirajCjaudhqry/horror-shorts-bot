"""Get a YouTube refresh token for the Horror Shorts bot.

Two ways to use it:

1) Manual (no local browser needed, works from a phone):
     python tools/youtube_auth.py --client-secret client_secret.json --url
   Open the printed URL, approve access. The browser then fails to load
   http://localhost:8765/?... - copy that full address from the address bar and run:
     python tools/youtube_auth.py --client-secret client_secret.json --code "<full redirect url or code>"

2) On a computer with a browser:
     python tools/youtube_auth.py --client-secret client_secret.json
"""
import argparse
import json
import sys
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
REDIRECT_URI = "http://localhost:8765/"
STATE_FILE = Path(".oauth_state.json")


def make_flow(client_secret_path: str):
    from google_auth_oauthlib.flow import InstalledAppFlow

    info = json.loads(Path(client_secret_path).read_text(encoding="utf-8"))
    # Accept both "installed" and "web" client files.
    if "web" in info and "installed" not in info:
        info = {"installed": info["web"]}
    flow = InstalledAppFlow.from_client_config(info, SCOPES, redirect_uri=REDIRECT_URI)
    return flow


def extract_code(value: str) -> str:
    value = unquote(value.strip())
    if "code=" in value:
        parsed = urlparse(value if "://" in value else "http://x/?" + value)
        codes = parse_qs(parsed.query).get("code")
        if codes:
            return codes[0]
        return value.split("code=", 1)[1].split("&", 1)[0]
    return value


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--client-secret", default="client_secret.json")
    parser.add_argument("--url", action="store_true", help="print the Google consent URL")
    parser.add_argument("--code", help="the redirect URL or code copied after approving")
    parser.add_argument("--out", default="", help="write the refresh token to this file")
    parser.add_argument("--quiet", action="store_true", help="do not print the refresh token")
    args = parser.parse_args()

    flow = make_flow(args.client_secret)

    if args.url:
        auth_url, state = flow.authorization_url(
            access_type="offline",
            prompt="consent",
            include_granted_scopes="true",
        )
        saved = {"state": state}
        if getattr(flow, "code_verifier", None):
            saved["code_verifier"] = flow.code_verifier
        STATE_FILE.write_text(json.dumps(saved), encoding="utf-8")
        print(auth_url)
        return 0

    if args.code:
        if STATE_FILE.exists():
            saved = json.loads(STATE_FILE.read_text(encoding="utf-8"))
            if saved.get("code_verifier"):
                flow.code_verifier = saved["code_verifier"]
        code = extract_code(args.code)
        flow.fetch_token(code=code)
        refresh_token = flow.credentials.refresh_token
        if not refresh_token:
            print("ERROR: Google did not return a refresh token. Remove app access at "
                  "https://myaccount.google.com/permissions and run again with --url.", file=sys.stderr)
            return 1
        STATE_FILE.unlink(missing_ok=True)
        if args.out:
            Path(args.out).write_text(refresh_token.strip(), encoding="utf-8")
            print(f"Refresh token saved to {args.out}")
        if not args.quiet:
            print("YOUTUBE_REFRESH_TOKEN:")
            print(refresh_token)
        return 0

    # Local browser flow.
    credentials = flow.run_local_server(port=8765, open_browser=True, access_type="offline", prompt="consent")
    refresh_token = credentials.refresh_token
    if args.out:
        Path(args.out).write_text(refresh_token.strip(), encoding="utf-8")
        print(f"Refresh token saved to {args.out}")
    if not args.quiet:
        print("YOUTUBE_REFRESH_TOKEN:")
        print(refresh_token)
    return 0


if __name__ == "__main__":
    sys.exit(main())
