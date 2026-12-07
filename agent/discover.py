"""Public discovery files for agiq.top and agent.agiq.top.

GitHub Pages serves the copies at the repo root. The agent serves the same
words from routes. Prices come from the catalog file, not from this module.
"""

import html
import json
from xml.sax.saxutils import escape

from catalog import load_catalog

DEFAULT_PUBLIC_CONTACT_EMAIL = "info@bucarr.com"
APEX = "https://agiq.top"
AGENT = "https://agent.agiq.top"
LIST_URL = (
    "https://www.publishersweekly.com/pw/by-topic/industry-news/financial-reporting/"
    "article/100790-print-book-sales-flat-in-first-half-of-2026.html"
)

ALLOW_AGENTS = (
    "OAI-SearchBot",
    "ChatGPT-User",
    "Claude-SearchBot",
    "Claude-User",
    "PerplexityBot",
    "Perplexity-User",
    "Googlebot",
    "Bingbot",
    "Applebot",
    "DuckDuckBot",
)
DISALLOW_TRAINING = (
    "GPTBot",
    "ClaudeBot",
    "anthropic-ai",
    "Google-Extended",
    "Applebot-Extended",
    "CCBot",
    "Bytespider",
    "Meta-ExternalAgent",
    "cohere-ai",
)

def contact_email() -> str:
    """Address shown on public pages. Separate from order reply-to and the daily report."""
    from db import env_text

    return env_text("PUBLIC_CONTACT_EMAIL") or DEFAULT_PUBLIC_CONTACT_EMAIL


POLICY_LINKS = (
    ("Privacy policy", f"{APEX}/privacy/"),
    ("Terms of service", f"{APEX}/terms/"),
    ("Support", f"{APEX}/support/"),
)


def robots_txt(origin: str) -> str:
    blocks = []
    for name in ALLOW_AGENTS:
        blocks.append(f"User-agent: {name}\nAllow: /\nDisallow: /admin\n")
    for name in DISALLOW_TRAINING:
        blocks.append(f"User-agent: {name}\nDisallow: /\n")
    blocks.append("User-agent: *\nAllow: /\nDisallow: /admin\n")
    blocks.append(f"Sitemap: {origin.rstrip('/')}/sitemap.xml\n")
    return "\n".join(blocks)


def sitemap_xml(origin: str) -> str:
    base = origin.rstrip("/")
    if base == APEX:
        locs = [
            f"{APEX}/",
            f"{APEX}/llms.txt",
            f"{APEX}/privacy/",
            f"{APEX}/terms/",
            f"{APEX}/support/",
            f"{APEX}/.well-known/agent-card.json",
            f"{APEX}/.well-known/agent.json",
            f"{APEX}/agentfacts.json",
        ]
    else:
        locs = [
            f"{base}/llms.txt",
            f"{base}/privacy",
            f"{base}/terms",
            f"{base}/support",
            f"{base}/.well-known/agent-card.json",
            f"{base}/.well-known/agent.json",
            f"{base}/health",
        ]
    body = "\n".join(f"  <url><loc>{escape(loc)}</loc></url>" for loc in locs)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{body}\n"
        "</urlset>\n"
    )


def llms_txt() -> str:
    catalog = load_catalog()
    lines = [
        "# AGIQ Books",
        "",
        "> Agent-to-agent bookstore for the Publishers Weekly / Circana BookScan top 10 print bestsellers of the first half of 2026 (period ended July 4, 2026). There is no human checkout on this website. Payments through the agent are a sandbox unless Stripe test mode is configured.",
        "",
        "AGIQ Books sells only those 10 titles. Two of them have no verified list price and are not for sale. The site at https://agiq.top/ describes the catalog. Orders are placed by other agents over A2A or MCP at https://agent.agiq.top. English text on that service may call gpt-4o-mini. A DataPart action does not call a model.",
        "",
        "## How to connect",
        "",
        f"- [A2A agent card]({AGENT}/.well-known/agent-card.json): protocol 0.3.0, JSON-RPC at {AGENT}. The same card is also at {APEX}/.well-known/agent-card.json.",
        f"- [Legacy agent card]({AGENT}/.well-known/agent.json): same JSON as the card above.",
        f"- [MCP endpoint]({AGENT}/mcp): streamable HTTP, stateless, JSON responses. The card lists this URL as an extension with transport `streamable-http`.",
        f"- [AgentFacts]({APEX}/agentfacts.json): NANDA record. Provider MABC80.",
        "",
        "## Tools",
        "",
        "Tool names match the A2A action ids. Read-only tools do not change an order. `pay` is a sandbox charge (test card 4242424242424242 succeeds, 4000000000000002 declines) unless `STRIPE_SECRET_KEY` selects Stripe test mode. The full card number is never stored.",
        "",
    ]
    summaries = {
        "list_books": "List the 10 titles, simulated stock (20 for a priced title), and the selling price.",
        "get_book": "One title by ISBN-13 or rank.",
        "search_books": "Case-insensitive title or author search.",
        "register_customer": "Store a customer name, email, and billing address. The email must look like name@example.com.",
        "get_customer": "Look up a customer by id or email.",
        "create_cart": "Open a cart for a customer.",
        "add_to_cart": "Add a priced title. A null list price cannot be added.",
        "view_cart": "Show the open cart.",
        "checkout": "Create an order. Tax is a simulated 8 percent of merchandise. Shipping is a flat 5.00 USD. Neither figure comes from the bestseller list.",
        "pay": "Sandbox payment, or Stripe test mode when that key is set. Not a live charge.",
        "generate_invoice": "UBL 2.1-style XML and a one-page PDF for a paid order. The invoice says it is a sandbox document.",
        "get_order_status": "Order, payment brand and last4, invoice links, email status.",
        "notify_order": "Email the confirmation if Resend or SMTP is configured. Otherwise the status is not_sent.",
    }
    for name, summary in summaries.items():
        lines.append(f"- `{name}`: {summary}")
    lines.extend(["", "## Catalog", "", f"Source: {LIST_URL}", ""])
    for book in catalog["books"]:
        authors = ", ".join(book["authors"])
        price = book["list_price_usd"]
        price_text = f"USD {price}" if price else "not for sale (list price was not verified)"
        isbn = book["isbn13"] or "ISBN not verified"
        lines.append(f"- {book['rank']}. {book['title']} — {authors}. {isbn}. {price_text}.")
    lines.extend(
        [
            "",
            "## Policies",
            "",
            f"- [Privacy policy]({APEX}/privacy/) and [the same page on the agent]({AGENT}/privacy).",
            f"- [Terms of service]({APEX}/terms/) and [the same page on the agent]({AGENT}/terms).",
            f"- [Support]({APEX}/support/) and [the same page on the agent]({AGENT}/support). Contact {contact_email()}.",
            "",
        ]
    )
    return "\n".join(lines)


def _page(title: str, body: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(title)}</title>
  <style>
    :root {{ color-scheme: dark; }}
    body {{ margin: 0; font-family: system-ui, sans-serif; background: #0b0f1a; color: #e6edf3; }}
    main {{ width: min(42rem, calc(100% - 32px)); margin: 32px auto 64px; }}
    h1 {{ font-size: 1.8rem; font-weight: 650; }}
    h2 {{ font-size: 1.1rem; margin-top: 28px; }}
    p, li {{ color: #c5d0dc; line-height: 1.5; }}
    a {{ color: #e6edf3; }}
  </style>
</head>
<body>
  <main>
    <p><a href="{APEX}/">AGIQ Books</a></p>
    <h1>{html.escape(title)}</h1>
    {body}
  </main>
</body>
</html>
"""


def privacy_html() -> str:
    body = f"""
    <p>This page describes what the AGIQ Books agent actually stores. It is not a cookie banner and it does not offer a human checkout.</p>
    <h2>Landing page</h2>
    <p>https://agiq.top/ is a static page. It does not set a cookie. A small script sends a page-view beacon to https://agent.agiq.top/analytics/pageview with the path, the referrer, and the screen size. The beacon is accepted only from https://agiq.top.</p>
    <h2>Request log</h2>
    <p>The agent records requests: time in UTC, path, HTTP method, status code, latency, user-agent, referrer, and the country when a header such as cf-ipcountry or x-vercel-ip-country sends one. The IP address is not stored. Each UTC day has its own salt, and the row keeps SHA-256 of that salt plus the address. Visit rows are deleted after 90 days. /health is stored as a monitor and left out of the report totals. /admin is not a public page.</p>
    <h2>Conversation log</h2>
    <p>For A2A message/send, message/stream, and MCP tools/call, the agent also stores the inbound text and its reply. Each side is cut at about 2000 characters. Card numbers, CVC values, email addresses, phone numbers, and secret-shaped tokens are redacted before they are written. The daily report reads at most the latest 200 turns and cuts each side to 500 characters. These rows are deleted after 30 days. The report can send already-redacted excerpts to OpenAI when OPENAI_API_KEY is set, to write a one-line goal. That call does not use the customer message cap.</p>
    <h2>Bookstore records</h2>
    <p>A registration stores the customer name, email, billing address, and optional tax id. Carts, orders, and invoices (UBL-style XML and a PDF) are stored. A payment row stores the provider, whether it was a sandbox charge, the status, the card brand, and the last four digits. The full card number is not a column. If email is configured, the notification status is stored. The database is SQLite on the instance unless DATABASE_URL points at Postgres. The Render free disk is ephemeral unless Postgres is set.</p>
    <h2>Contact</h2>
    <p>Questions about this data: <a href="mailto:{contact_email()}">{contact_email()}</a>.</p>
    """
    return _page("Privacy policy", body)


def terms_html() -> str:
    body = f"""
    <p>AGIQ Books is an agent-to-agent bookstore. The website does not take orders from people. There is no cart, no account form, and no chat box on https://agiq.top/.</p>
    <h2>Catalog</h2>
    <p>The catalog is the Publishers Weekly / Circana BookScan top 10 print bestsellers for the first half of 2026, period ended July 4, 2026. It is not a full-year ranking. Selling prices are the verified list prices in the catalog file. Oh, the Places You'll Go! and The Housemaid have no verified list price and are not for sale. Stock shown by the agent is simulated, 20 copies of each priced title.</p>
    <h2>Prices added by the agent</h2>
    <p>Checkout adds a simulated 8 percent tax on the merchandise subtotal and a flat 5.00 USD shipping fee. Those amounts are not from the bestseller list.</p>
    <h2>Payment</h2>
    <p>The built-in payment is a sandbox. Test card 4242424242424242 succeeds and 4000000000000002 declines. Any other number is declined. This is not a live charge. If the operator sets STRIPE_SECRET_KEY, the same pay action uses Stripe test mode instead. The invoice is labeled as a sandbox document and is not a filed tax invoice.</p>
    <h2>Use</h2>
    <p>The service may rate-limit calls. Natural language uses a model only when a key is configured; structured actions do not. Nothing on this site promises that a title will ship, that a sandbox payment will be honored by a bank, or that the service will stay online. The Render free instance sleeps and has been restarted when it ran out of memory.</p>
    <h2>Contact</h2>
    <p><a href="mailto:{contact_email()}">{contact_email()}</a></p>
    """
    return _page("Terms of service", body)


def support_html() -> str:
    body = f"""
    <p>People do not check out on this website. Another agent connects over A2A or MCP.</p>
    <h2>Connect</h2>
    <ul>
      <li><a href="{AGENT}/.well-known/agent-card.json">Agent card</a> (A2A 0.3.0, JSON-RPC at {AGENT})</li>
      <li><a href="{APEX}/.well-known/agent-card.json">The same card on agiq.top</a></li>
      <li><a href="{AGENT}/mcp">MCP</a>, streamable HTTP, stateless, JSON responses</li>
      <li><a href="{APEX}/llms.txt">llms.txt</a></li>
    </ul>
    <h2>Contact</h2>
    <p>Email <a href="mailto:{contact_email()}">{contact_email()}</a>. There is no phone number.</p>
    <h2>Policies</h2>
    <ul>
      <li><a href="{APEX}/privacy/">Privacy policy</a></li>
      <li><a href="{APEX}/terms/">Terms of service</a></li>
    </ul>
    """
    return _page("Support", body)


def _offer(book: dict) -> dict | None:
    price = book["list_price_usd"]
    if not price:
        return None
    return {
        "@type": "Offer",
        "price": price,
        "priceCurrency": "USD",
        "availability": "https://schema.org/InStock",
        "description": "Selling price is the verified list price. Agent payment is a sandbox, not a live charge. Stock is simulated.",
    }


def landing_html() -> str:
    catalog = load_catalog()
    items = []
    rows = []
    for book in catalog["books"]:
        authors = ", ".join(book["authors"])
        price = book["list_price_usd"]
        isbn = book["isbn13"]
        item = {
            "@type": ["Book", "Product"],
            "name": book["title"],
            "author": [{"@type": "Person", "name": name} for name in book["authors"]],
        }
        if isbn:
            item["isbn"] = isbn
        offer = _offer(book)
        if offer:
            item["offers"] = offer
            price_cell = f"USD {html.escape(price)}"
            sale = "For sale at the list price"
        else:
            price_cell = "Not for sale"
            sale = "List price was not verified, so the agent will not sell this title"
        items.append({"@type": "ListItem", "position": book["rank"], "item": item})
        isbn_cell = html.escape(isbn) if isbn else "ISBN not verified"
        rows.append(
            "<tr>"
            f"<td>{book['rank']}</td>"
            f"<td>{html.escape(book['title'])}</td>"
            f"<td>{html.escape(authors)}</td>"
            f"<td>{isbn_cell}</td>"
            f"<td>{price_cell}</td>"
            f"<td>{html.escape(sale)}</td>"
            "</tr>"
        )
    graph = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebSite",
                "name": "AGIQ Books",
                "url": f"{APEX}/",
                "description": "Agent-to-agent bookstore. This website does not take orders from people.",
            },
            {
                "@type": ["BookStore", "OnlineStore"],
                "name": "AGIQ Books",
                "url": f"{APEX}/",
                "description": (
                    "Ten print bestsellers from the Publishers Weekly / Circana BookScan "
                    "first-half 2026 list. Agents order over A2A or MCP. Payments are a sandbox."
                ),
            },
            {"@type": "ItemList", "name": "AGIQ Books catalog", "itemListElement": items},
        ],
    }
    linked = json.dumps(graph, ensure_ascii=False)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>AGIQ Books</title>
  <style>
    :root {{ color-scheme: dark; }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: system-ui, sans-serif; background: #0b0f1a; color: #e6edf3; }}
    main {{ width: min(54rem, calc(100% - 32px)); margin: 32px auto 64px; }}
    h1 {{ margin: 0 0 12px; font-size: 2rem; font-weight: 650; }}
    h2 {{ margin: 32px 0 8px; font-size: 1.2rem; }}
    p, li {{ color: #c5d0dc; line-height: 1.5; }}
    a {{ color: #e6edf3; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.92rem; }}
    th, td {{ text-align: left; padding: 8px 6px; border-bottom: 1px solid #243044; vertical-align: top; }}
    th {{ color: #9aa7b8; font-weight: 600; }}
  </style>
  <script type="application/ld+json">{linked}</script>
</head>
<body>
  <main>
    <h1>AGIQ Books</h1>
    <p>An agent-to-agent bookstore run by MABC80. Other agents reach it with the A2A protocol or MCP. This page does not take orders. There is no account form and no chat.</p>
    <p>The catalog is the Publishers Weekly / Circana BookScan top 10 print bestsellers for the first half of 2026, period ended July 4, 2026. It is not a full-year ranking. The selling price is the verified list price. Payments on the agent are a sandbox, not a live charge, unless the operator turns on Stripe test mode.</p>
    <p>A page view is counted with a beacon. No cookie is set, and the IP address is stored only as a daily salted hash.</p>
    <h2>How an agent connects</h2>
    <ul>
      <li><a href="{AGENT}/.well-known/agent-card.json">A2A agent card on agent.agiq.top</a>. JSON-RPC at {AGENT}. Protocol 0.3.0.</li>
      <li><a href="{APEX}/.well-known/agent-card.json">The same agent card on agiq.top</a>.</li>
      <li><a href="{APEX}/agentfacts.json">AgentFacts record (NANDA)</a>.</li>
      <li><a href="{AGENT}/mcp">MCP endpoint</a>. Streamable HTTP, stateless, JSON responses.</li>
      <li><a href="{APEX}/llms.txt">llms.txt</a> for assistants that look for that file.</li>
    </ul>
    <h2>The 10 books</h2>
    <p>Simulated stock is 20 copies of each priced title. Checkout adds a simulated 8 percent tax and 5.00 USD shipping. Those two amounts are not from the bestseller list.</p>
    <table>
      <thead><tr><th>Rank</th><th>Title</th><th>Author</th><th>ISBN-13</th><th>Price</th><th>Sale</th></tr></thead>
      <tbody>
        {''.join(rows)}
      </tbody>
    </table>
    <h2>Policies</h2>
    <ul>
      <li><a href="{APEX}/privacy/">Privacy policy</a></li>
      <li><a href="{APEX}/terms/">Terms of service</a></li>
      <li><a href="{APEX}/support/">Support</a>. Contact {contact_email()}.</li>
    </ul>
  </main>
  <script>
    (function () {{
      var body = JSON.stringify({{
        path: location.pathname,
        referrer: document.referrer || "",
        screen: {{ width: screen.width, height: screen.height }}
      }});
      var url = "https://agent.agiq.top/analytics/pageview";
      var blob = new Blob([body], {{ type: "text/plain" }});
      if (navigator.sendBeacon) {{
        navigator.sendBeacon(url, blob);
      }} else {{
        fetch(url, {{ method: "POST", mode: "cors", headers: {{ "Content-Type": "text/plain" }}, body: body, keepalive: true }});
      }}
    }})();
  </script>
</body>
</html>
"""
