
import os
import json
import hmac
import logging

from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs

from flashscorescraper import (
    scrape_event,
    scrape_event_info,
    scrape_league,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("FFHubAPI")

API_TOKEN = os.environ.get("API_TOKEN")

if not API_TOKEN:
    raise RuntimeError("API_TOKEN environment variable is required.")

PORT = int(os.environ.get("PORT", "10000"))


def valid_flashscore_url(url):
    try:
        parsed = urlparse(url)
        hostname = (parsed.hostname or "").lower()

        return (
            parsed.scheme == "https"
            and (
                hostname == "flashscore.com"
                or hostname.endswith(".flashscore.com")
            )
        )
    except Exception:
        return False


def json_default(value):
    if hasattr(value, "__dict__"):
        return value.__dict__
    return str(value)


class FFHubHandler(BaseHTTPRequestHandler):

    def send_json(self, status, data):
        body = json.dumps(
            data,
            default=json_default
        ).encode("utf-8")

        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):

        parsed = urlparse(self.path)
        path = parsed.path
        params = parse_qs(parsed.query)

        if path == "/health":
            return self.send_json(200, {
                "status": "online",
                "service": "FF Hub Flashscore Feed"
            })

        supplied_token = self.headers.get(
            "Authorization", ""
        )

        expected_token = "Bearer " + API_TOKEN

        if not hmac.compare_digest(
            supplied_token,
            expected_token
        ):
            return self.send_json(401, {
                "error": "Unauthorized"
            })

        try:

            if path == "/league":
                url = params.get("url", [""])[0]
                sport = params.get("sport", [None])[0]

                if not valid_flashscore_url(url):
                    return self.send_json(400, {
                        "error": "A valid Flashscore URL is required"
                    })

                result = scrape_league(
                    url,
                    sport=sport,
                    engine="playwright",
                    timeout=30
                )

                return self.send_json(200, {
                    "success": True,
                    "data": result
                })

            elif path == "/event":
                url = params.get("url", [""])[0]
                sport = params.get("sport", [None])[0]

                with_stats = (
                    params.get("with_stats", ["false"])[0].lower()
                    == "true"
                )

                if not valid_flashscore_url(url):
                    return self.send_json(400, {
                        "error": "A valid Flashscore URL is required"
                    })

                result = scrape_event(
                    url,
                    sport=sport,
                    engine="playwright",
                    timeout=30,
                    with_stats=with_stats
                )

                return self.send_json(200, {
                    "success": True,
                    "data": result
                })

            elif path == "/event-info":
                url = params.get("url", [""])[0]
                sport = params.get("sport", [None])[0]

                if not valid_flashscore_url(url):
                    return self.send_json(400, {
                        "error": "A valid Flashscore URL is required"
                    })

                result = scrape_event_info(
                    url,
                    sport=sport,
                    engine="playwright",
                    timeout=30
                )

                return self.send_json(200, {
                    "success": True,
                    "data": result
                })

            else:
                return self.send_json(404, {
                    "error": "Endpoint not found"
                })

        except Exception:
            logger.exception("Scraping request failed")

            return self.send_json(500, {
                "error": "The scraping request failed"
            })

    def log_message(self, format, *args):
        logger.info(format % args)


if __name__ == "__main__":

    server = HTTPServer(
        ("0.0.0.0", PORT),
        FFHubHandler
    )

    logger.info("FF Hub API running on port %s", PORT)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
