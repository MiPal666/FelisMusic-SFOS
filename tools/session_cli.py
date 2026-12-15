"""Phone test for the application's persistent session (no credentials in output)."""

import argparse
import ctypes
import json
import sys
from felismusic.session import SessionStore, SessionError


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group(required=True)
    actions.add_argument("--import-browser", action="store_true")
    actions.add_argument("--import-webview", action="store_true")
    actions.add_argument("--check", action="store_true")
    actions.add_argument("--logout", action="store_true")
    parser.add_argument("--authuser", type=int, choices=range(10), default=0)
    args = parser.parse_args()
    try:
        ctypes.CDLL(None).felismusic_secrets_rpc
    except AttributeError:
        print(json.dumps({"status": "SECURE_STORAGE_REQUIRES_NATIVE_APP"}))
        return 1
    store = SessionStore()
    if args.import_webview:
        print("Verifying FelisMusic WebView session before saving...", flush=True)
        report = store.import_webview(authuser=args.authuser)
    elif args.import_browser:
        print("Verifying browser session before saving...", flush=True)
        report = store.import_browser(authuser=args.authuser)
    elif args.logout:
        report = store.logout()
    else:
        print("Loading saved app session; browser cookies will not be read...", flush=True)
        report = store.check_saved()
    if not args.logout:
        try:
            with store.api() as api:
                report["playlist_sample_count"] = len(api.get_library_playlists(limit=5))
            report["library_access"] = "ok"
        except Exception:
            report["library_access"] = "failed_session_kept"
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SessionError as error:
        print(json.dumps({"status": str(error)}))
        sys.exit(1)
    except Exception as error:
        print(json.dumps({"status": "OPERATION_FAILED", "error_type": type(error).__name__}))
        sys.exit(1)
