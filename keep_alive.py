"""Keep Alive Web Server for Render & UptimeRobot Monitoring.

Runs a lightweight HTTP server in a background daemon thread so hosting platforms
like Render detect an active web service, and uptime monitoring tools (e.g.,
UptimeRobot, cron-job.org) can ping the service to keep it alive 24/7.
"""

import os
import json
import logging
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler

logger = logging.getLogger("keep_alive")


class KeepAliveHandler(BaseHTTPRequestHandler):
    """HTTP Request Handler for health check and keep-alive pings."""

    def _send_alive_response(self, content_type: str = "text/html; charset=utf-8", body: str = "") -> None:
        try:
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body.encode("utf-8"))))
            self.send_header("Connection", "close")
            self.end_headers()
            if self.command != "HEAD" and body:
                self.wfile.write(body.encode("utf-8"))
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_GET(self) -> None:
        """Handle incoming HTTP GET requests."""
        if self.path in ("/health", "/ping"):
            data = json.dumps({
                "status": "healthy",
                "service": "Daily Bible Verse Bot",
                "alive": True
            })
            self._send_alive_response(content_type="application/json", body=data)
        else:
            html = (
                "<!DOCTYPE html>\n"
                "<html>\n"
                "<head><title>Daily Bible Verse Bot - Active</title></head>\n"
                "<body style='font-family: sans-serif; text-align: center; padding-top: 50px;'>\n"
                "<h1>📖 Daily Bible Verse Bot is Online</h1>\n"
                "<p>Status: <span style='color: green; font-weight: bold;'>Active &amp; Running</span></p>\n"
                "<p>Keep-alive ping received successfully.</p>\n"
                "</body>\n"
                "</html>"
            )
            self._send_alive_response(content_type="text/html; charset=utf-8", body=html)

    def do_HEAD(self) -> None:
        """Handle incoming HTTP HEAD requests (often used by UptimeRobot)."""
        self.do_GET()

    def log_message(self, format: str, *args) -> None:
        """Suppress noisy access logs, recording at debug level instead."""
        logger.debug("%s - - [%s] %s", self.address_string(), self.log_date_time_string(), format % args)


def run_server(host: str = "0.0.0.0", port: int = 8080) -> None:
    """Run the HTTP server instance."""
    try:
        server_address = (host, port)
        httpd = HTTPServer(server_address, KeepAliveHandler)
        logger.info(f"Keep-alive server listening on http://{host}:{port}")
        httpd.serve_forever()
    except OSError as e:
        logger.warning(f"Could not start keep-alive server on {host}:{port}: {e}")
    except Exception as e:
        logger.error(f"Keep-alive server encountered an error: {e}", exc_info=True)


def keep_alive(host: str = "0.0.0.0", port: int | None = None) -> threading.Thread:
    """Start the keep-alive HTTP server in a background daemon thread.

    Parameters:
        host: Hostname or IP to bind (default: 0.0.0.0).
        port: Port to listen on. Defaults to environment variable PORT or 8080.

    Returns:
        The started threading.Thread object.
    """
    if port is None:
        port = int(os.getenv("PORT", "8080"))

    thread = threading.Thread(
        target=run_server,
        args=(host, port),
        name="KeepAliveServerThread",
        daemon=True,
    )
    thread.start()
    return thread


if __name__ == "__main__":
    import time
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
    port_env = int(os.getenv("PORT", "8080"))
    print(f"Starting standalone keep-alive server on port {port_env}...")
    keep_alive(port=port_env)
    print("Keep-alive server is running! Press Ctrl+C to terminate.")
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        print("\nKeep-alive server stopped.")
