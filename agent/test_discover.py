"""Discovery files, MCP annotations, and report actor names."""

import json
import os
import unittest
from pathlib import Path

os.environ["A2A_FAKE_LLM"] = "1"
os.environ.pop("OPENAI_API_KEY", None)

import app  # noqa: E402
from actions import ACTIONS  # noqa: E402
from analytics import actor_display_name  # noqa: E402
from catalog import load_catalog  # noqa: E402
from discover import (  # noqa: E402
    APEX,
    AGENT,
    ALLOW_AGENTS,
    DISALLOW_TRAINING,
    landing_html,
    llms_txt,
    privacy_html,
    robots_txt,
    sitemap_xml,
    support_html,
    terms_html,
)
from starlette.testclient import TestClient  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


class ActorNameTests(unittest.TestCase):
    def test_token_anywhere_in_the_user_agent(self):
        cases = [
            (
                "Mozilla/5.0 (compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot)",
                "OAI-SearchBot",
            ),
            ("Mozilla/5.0 Chrome/120.0.0.0 Safari/537.36 Googlebot/2.1", "Googlebot"),
            ("Mozilla/5.0 (compatible; Google-Extended)", "Google-Extended"),
            ("compatible; Applebot-Extended/1.0", "Applebot-Extended"),
            ("ChatGPT-User/1.0", "ChatGPT-User"),
            ("Claude-SearchBot/1.0", "Claude-SearchBot"),
            ("something Claude-Web/1.0 extra", "Claude-Web"),
            ("SealKeeperBot/1.0", "SealKeeperBot"),
            ("prefix AgenstryBot/0.4 suffix", "AgenstryBot"),
            ("MyCustomBot/1.0", "MyCustomBot"),
            ("PerplexityBot/1.0", "PerplexityBot"),
            ("GPTBot/1.0", "GPTBot"),
        ]
        for user_agent, expected in cases:
            self.assertEqual(actor_display_name(None, user_agent), expected, user_agent)
            self.assertNotEqual(actor_display_name(None, user_agent), user_agent[:80])

    def test_declared_name_remains_when_no_bot_token(self):
        self.assertEqual(actor_display_name("Shelf Agent", "python-httpx/0.28.1"), "Shelf Agent")
        self.assertEqual(actor_display_name(None, "curl/8.7.1"), "(unnamed)")

    def test_full_user_agent_stays_in_the_report_row(self):
        from datetime import datetime, timezone

        from analytics import build_report
        from bookstore import Bookstore
        from db import Visit

        ua = "Mozilla/5.0 (compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot)"
        when = datetime(2026, 10, 26, 12, 0, tzinfo=timezone.utc)
        import tempfile

        with tempfile.TemporaryDirectory() as directory:
            store = Bookstore(database_url="sqlite:///" + str(Path(directory) / "books.sqlite"))
            with store.Session() as session:
                session.add(
                    Visit(
                        created_at=when,
                        kind="card_fetch",
                        method="GET",
                        path="/.well-known/agent-card.json",
                        status_code=200,
                        latency_ms=4,
                        user_agent=ua,
                        ip_hash="d" * 64,
                        referer="",
                        classification="known_bot",
                        classifier_reason="known crawler: OAI-SearchBot",
                        quota_limited=False,
                    )
                )
                session.commit()
            actors = build_report(store, when.date())["actors"]
        self.assertEqual(actors[0]["name"], "OAI-SearchBot")
        self.assertEqual(actors[0]["user_agent"], ua)


class DiscoveryFileTests(unittest.TestCase):
    def test_apex_files_match_the_generator(self):
        self.assertEqual((ROOT / "robots.txt").read_text(), robots_txt(APEX))
        self.assertEqual((ROOT / "llms.txt").read_text(), llms_txt())
        self.assertEqual((ROOT / "sitemap.xml").read_text(), sitemap_xml(APEX))
        self.assertEqual((ROOT / "index.html").read_text(), landing_html())
        self.assertEqual((ROOT / "privacy" / "index.html").read_text(), privacy_html())
        self.assertEqual((ROOT / "terms" / "index.html").read_text(), terms_html())
        self.assertEqual((ROOT / "support" / "index.html").read_text(), support_html())
        robots = (ROOT / "robots.txt").read_text()
        for name in ALLOW_AGENTS:
            self.assertIn(f"User-agent: {name}\nAllow: /", robots)
        for name in DISALLOW_TRAINING:
            self.assertIn(f"User-agent: {name}\nDisallow: /", robots)
        self.assertIn("User-agent: *\nAllow: /\nDisallow: /admin", robots)
        self.assertIn("Sitemap: https://agiq.top/sitemap.xml", robots)
        page = (ROOT / "index.html").read_text()
        self.assertNotIn("<form", page.lower())
        self.assertNotIn("message/send", page)
        linked = json.loads(page.split('type="application/ld+json">', 1)[1].split("</script>", 1)[0])
        types = []
        for node in linked["@graph"]:
            kind = node["@type"]
            types.extend(kind if isinstance(kind, list) else [kind])
        self.assertIn("WebSite", types)
        self.assertIn("BookStore", types)
        self.assertIn("OnlineStore", types)
        self.assertIn("ItemList", types)
        for book in load_catalog()["books"]:
            self.assertIn(book["title"], page)
            if book["list_price_usd"]:
                self.assertIn(book["list_price_usd"], page)
        self.assertIn("Not for sale", page)
        self.assertIn("https://agiq.top/privacy/", page)
        facts = json.loads((ROOT / "agentfacts.json").read_text())
        self.assertEqual(facts["contact_email"], "info@bucarr.com")
        self.assertIn("info@bucarr.com", facts["description"])
        self.assertNotIn("hotmail.com", facts["description"])
        for path in (
            ROOT / "support" / "index.html",
            ROOT / "privacy" / "index.html",
            ROOT / "terms" / "index.html",
            ROOT / "index.html",
            ROOT / "llms.txt",
        ):
            text = path.read_text()
            self.assertIn("info@bucarr.com", text)
            self.assertNotIn("mbueno74@hotmail.com", text)

    def test_public_contact_ignores_the_reply_to_mailbox(self):
        os.environ["EMAIL_REPLY_TO"] = "mbueno74@hotmail.com"
        os.environ["REPORT_EMAIL_TO"] = "mbueno74@hotmail.com"
        os.environ.pop("PUBLIC_CONTACT_EMAIL", None)
        try:
            self.assertIn("info@bucarr.com", support_html())
            self.assertNotIn("hotmail.com", support_html())
            os.environ["PUBLIC_CONTACT_EMAIL"] = "desk@example.com"
            self.assertIn("desk@example.com", support_html())
            self.assertNotIn("info@bucarr.com", support_html())
        finally:
            os.environ.pop("EMAIL_REPLY_TO", None)
            os.environ.pop("REPORT_EMAIL_TO", None)
            os.environ.pop("PUBLIC_CONTACT_EMAIL", None)

    def test_agent_routes_serve_the_same_words(self):
        import tempfile

        previous = os.environ.get("PUBLIC_URL")
        os.environ["PUBLIC_URL"] = AGENT
        try:
            client = TestClient(app.create_app(database_url="sqlite:///" + str(Path(tempfile.mkdtemp()) / "b.sqlite")))
            with client:
                robots = client.get("/robots.txt")
                self.assertEqual(robots.status_code, 200)
                self.assertIn("Sitemap: https://agent.agiq.top/sitemap.xml", robots.text)
                self.assertIn("User-agent: GPTBot\nDisallow: /", robots.text)
                self.assertEqual(client.get("/llms.txt").text, llms_txt())
                site = client.get("/sitemap.xml")
                self.assertEqual(site.status_code, 200)
                self.assertIn("https://agent.agiq.top/privacy", site.text)
                self.assertNotIn("/admin", site.text)
                self.assertEqual(client.get("/privacy").text, privacy_html())
                self.assertEqual(client.get("/terms").text, terms_html())
                self.assertEqual(client.get("/support").text, support_html())
                card = client.get("/.well-known/agent-card.json").json()
                self.assertIn("https://agiq.top/privacy/", card["description"])
                self.assertIn("https://agiq.top/terms/", card["description"])
                self.assertIn("https://agiq.top/support/", card["description"])
        finally:
            if previous is None:
                os.environ.pop("PUBLIC_URL", None)
            else:
                os.environ["PUBLIC_URL"] = previous


class McpAnnotationTests(unittest.TestCase):
    def test_every_tool_has_annotations(self):
        import tempfile

        client = TestClient(app.create_app(database_url="sqlite:///" + str(Path(tempfile.mkdtemp()) / "b.sqlite")))
        with client:
            response = client.post(
                "/mcp",
                headers={"Accept": "application/json, text/event-stream", "Content-Type": "application/json"},
                json={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
            )
        self.assertEqual(response.status_code, 200, response.text)
        tools = {tool["name"]: tool for tool in response.json()["result"]["tools"]}
        self.assertEqual(set(tools), {spec["id"] for spec in ACTIONS})
        for name, tool in tools.items():
            notes = tool["annotations"]
            self.assertTrue(notes["title"])
            for key in ("readOnlyHint", "destructiveHint", "idempotentHint", "openWorldHint"):
                self.assertIn(key, notes)
                self.assertIsInstance(notes[key], bool)
        self.assertTrue(tools["list_books"]["annotations"]["readOnlyHint"])
        self.assertFalse(tools["list_books"]["annotations"]["destructiveHint"])
        self.assertFalse(tools["pay"]["annotations"]["readOnlyHint"])
        self.assertTrue(tools["pay"]["annotations"]["openWorldHint"])
        self.assertTrue(tools["notify_order"]["annotations"]["openWorldHint"])
        self.assertTrue(tools["generate_invoice"]["annotations"]["idempotentHint"])


if __name__ == "__main__":
    unittest.main()
